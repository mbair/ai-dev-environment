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
