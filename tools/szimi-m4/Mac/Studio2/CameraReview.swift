import SwiftUI
import AVKit
import Combine

final class CameraReviewState:ObservableObject {
 @Published var choice=""
 @Published var verified=false
 @Published var position=0.5
 let left=AVPlayer()
 let right=AVPlayer()
}
struct CameraStill:NSViewRepresentable{
 let player:AVPlayer
 func makeNSView(context:Context)->AVPlayerView{let view=AVPlayerView();view.player=player;view.controlsStyle = .none;return view}
 func updateNSView(_ view:AVPlayerView,context:Context){}
}

/// Visual review at a corresponding reference instant; no modification until explicit save.
struct CameraReview:View {
 let project:Project
 let plan:EditPlan
 let line:CaptionLine
 let pairs:[CameraSync]
 let folder:URL
 let apply:(String)->Void
 @Environment(\.dismiss) private var dismiss
 @StateObject private var form=CameraReviewState()
 private var reference:Asset? { project.assets.first{$0.id==plan.asset} }
 private var candidates:[Asset] {
  project.assets.filter{a in a.verified && a.id != plan.asset && pairs.contains{($0.first==plan.asset && $0.second==a.id) || ($0.second==plan.asset && $0.first==a.id)}}
 }
 private var alternative:Asset? { candidates.first{$0.id==form.choice} }
 private var referenceTime:Double?{
  var remaining=(line.start+(line.end-line.start)*form.position)*1000
  for s in plan.spans where s.count==2{
   let size=Double(s[1]-s[0])
   if remaining<size {return (Double(s[0])+remaining)/1000}
   remaining-=size
  };return nil
 }
 private var alignment:(Double,Double)?{
  guard let pair=pairs.first(where:{($0.first==plan.asset && $0.second==form.choice)||($0.second==plan.asset && $0.first==form.choice)}),let d=pair.drift,let offset=pair.offsetSeconds,abs(d)<=0.005 else{return nil}
  let ratio=1+d
  return pair.first==plan.asset ? (ratio,offset):(1/ratio,-offset/ratio)
 }
 private var alternateTime:Double?{
  guard let t=referenceTime,let (ratio,offset)=alignment else{return nil}
  let other=(t-offset)/ratio
  guard other>=0,other<(alternative?.duration ?? 0) else{return nil}
  return other
 }
 private var intervalCovered:Bool{
  guard let (ratio,offset)=alignment,let alt=alternative else{return false}
  var elapsed=0.0
  for span in plan.spans where span.count==2{
   let length=Double(span[1]-span[0])/1000
   let lo=max(0,line.start-elapsed),hi=min(length,line.end-elapsed)
   if lo<hi{
    let first=(Double(span[0])/1000+lo-offset)/ratio
    let last=(Double(span[0])/1000+hi-offset)/ratio
    if first<0 || last>alt.duration{return false}
   }
   elapsed+=length
  }
  return line.end<=elapsed+0.001
 }
 var body:some View {
  VStack(alignment:.leading,spacing:16){
   Text("Ugyanaz a jelenet, másik kamera").font(.title2.bold())
   Text("Csak a képet változtatjuk meg. A kiválasztott főhang, a felirat és a korábbi változat megmarad.").foregroundStyle(.secondary)
   Text(line.text).font(.headline)
   Picker("Másik kamera",selection:$form.choice){ForEach(candidates){a in Text(a.name).tag(a.id)}}
   HStack(alignment:.top,spacing:12){
    VStack(alignment:.leading){Text("Eredeti kamera").font(.headline);CameraStill(player:form.left).aspectRatio(16/9,contentMode:.fit)}
    VStack(alignment:.leading){Text("Másik kamera").font(.headline);CameraStill(player:form.right).aspectRatio(16/9,contentMode:.fit)}
   }.frame(height:230)
   HStack{Text("Jeleneten belüli hely");Slider(value:$form.position,in:0.1...0.9);Text(String(format:"%.1f mp",line.start+(line.end-line.start)*form.position)).monospacedDigit()}
   if !intervalCovered{Label("A teljes mondat nincs mindkét felvételen. Válassz másik jelenetet.",systemImage:"exclamationmark.triangle").foregroundStyle(.orange)}
   Toggle("Ellenőriztem, hogy ugyanazt a jelenetet látom.",isOn:$form.verified).disabled(alternateTime==nil || !intervalCovered)
   HStack{
    Button("Mégsem"){dismiss()}
    Spacer()
    Button("Eredeti kamerakép visszaállítása"){apply(plan.asset)}
    Button("Másik kép alkalmazása"){apply(form.choice)}.buttonStyle(.borderedProminent).disabled(!form.verified || !intervalCovered || alternateTime==nil)
   }
  }.padding(24).frame(width:800)
   .onAppear{form.left.isMuted=true;form.right.isMuted=true;form.choice=candidates.first?.id ?? "";load()}
   .onChange(of:form.choice){_,_ in form.verified=false;load()}
   .onChange(of:form.position){_,_ in form.verified=false;seek()}
   .onDisappear{form.left.pause();form.right.pause()}
 }
 private func load(){
  form.left.pause();form.right.pause()
  if let a=reference{form.left.replaceCurrentItem(with:AVPlayerItem(url:folder.appendingPathComponent(a.path)))}
  if let a=alternative{form.right.replaceCurrentItem(with:AVPlayerItem(url:folder.appendingPathComponent(a.path)))}
  seek()
 }
 private func seek(){
  if let t=referenceTime{form.left.seek(to:CMTime(seconds:t,preferredTimescale:600),toleranceBefore:.zero,toleranceAfter:.zero)}
  if let t=alternateTime{form.right.seek(to:CMTime(seconds:t,preferredTimescale:600),toleranceBefore:.zero,toleranceAfter:.zero)}
 }
}
