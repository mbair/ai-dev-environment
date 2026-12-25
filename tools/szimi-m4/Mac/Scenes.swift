import Foundation
struct Scenes {
 struct Edit:Decodable {
  let fps:Int, length:Int, spans:[[Int]]
  let hook:[Int]?, montage:[Int]?
 }
 let frames:[Int]
 init?(_ project:URL,_ version:Int,_ count:Int){
  let path=version<=4 ? "Munka/v1/edit"+(version==1 ? "":String(version))+".json" : "Munka/v\(version)/plan.json"
  guard let data=try? Data(contentsOf:project.appendingPathComponent(path)),
        let edit=try? JSONDecoder().decode(Edit.self,from:data),
        edit.fps==30,edit.length==count,count>=330,count<2000000 else{return nil}
  // Negative keys identify intro/outro frames separately from source frames.
  var f=Array(-330 ..< -180)
  for span in edit.spans {
   guard span.count==2,span[0]>=0,span[1]>span[0],span[1]-span[0]<=count-f.count else{return nil}
   f.append(contentsOf:span[0]..<span[1])
  }
  if let hook=edit.hook, let montage=edit.montage {
   guard hook.count==2,hook[0]>=150,hook[0]<hook[1],hook[1]<=f.count else{return nil}
   let range=hook[0]..<hook[1]
   var start=Array(f[range])
   for t in montage {
    guard t>=5,t<=(f.count-20)/30 else{return nil}
    let first=f[t*30]
    start.append(contentsOf:first..<(first+20))
   }
   f.removeSubrange(range);f.insert(contentsOf:start,at:0)
  }
  f.append(contentsOf:-180 ..< 0)
  guard f.count==count else{return nil}
  frames=f
 }
 func locate(_ key:Int)->(Int,Bool){
  if let i=frames.lastIndex(of:key){return (i,true)}
  var best=0,distance=Int.max
  for (i,k) in frames.enumerated() where k>=0 {
   let d=abs(k-key)
   if d<=distance {best=i;distance=d}
  }
  return (best,false)
 }
}

// Studio 2 source-time mapping. Repeated source frames retain their occurrence
// index when possible; legacy Scenes.locate behavior remains unchanged.
enum SourceTimeline {
 static func map(_ seconds:Double,from old:[[Int]],to new:[[Int]])->(Double,Bool){
  func valid(_ spans:[[Int]])->Bool{
   !spans.isEmpty && spans.count<100_000 && spans.allSatisfy{$0.count==2 && $0[0]>=0 && $0[0]<$0[1] && $0[1]<=86_400_000}
  }
  guard seconds.isFinite,valid(old),valid(new) else{return (0,false)}
  let total=old.reduce(0){$0+$1[1]-$1[0]}
  var elapsed=Int(min(Double(total-1),max(0,seconds*1000)))
  let output=elapsed
  var source=0,occurrence=0,chosen=0
  for (i,s) in old.enumerated(){
   let length=s[1]-s[0]
   if elapsed<length{source=s[0]+elapsed;chosen=i;break}
   elapsed-=length
  }
  occurrence=old.prefix(chosen).filter{$0[0]<=source && source<$0[1]}.count
  var candidates:[Int]=[],offset=0,nearest=0,best=Int.max
  for s in new{
   if s[0]<=source && source<s[1]{candidates.append(offset+source-s[0])}
   for (t,pos) in [(s[0],offset),(s[1]-1,offset+s[1]-s[0]-1)]{
    let distance=abs(t-source)
    if distance<best || (distance==best && abs(pos-output)<abs(nearest-output)){best=distance;nearest=pos}
   }
   offset+=s[1]-s[0]
  }
  if candidates.indices.contains(occurrence){return (Double(candidates[occurrence])/1000,true)}
  if let last=candidates.last{return (Double(last)/1000,false)}
  return (Double(nearest)/1000,false)
 }
}
