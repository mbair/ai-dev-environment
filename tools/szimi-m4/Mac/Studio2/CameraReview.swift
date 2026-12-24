import SwiftUI
import AVKit
import Combine

final class CameraReviewState:ObservableObject {
 @Published var choice=""
 @Published var verified=false
 @Published var position=0.5
 @Published var leftReady=false
 @Published var rightReady=false
 @Published var anchor=0
 @Published var seen=Set<Int>()
}
final class FrameImageState:ObservableObject {
 @Published var image:NSImage?
 @Published var failed=false
}
private struct FrameRequest:Equatable {
 let url:URL?
 let seconds:Double?
}
/// Decode an actual still instead of relying on a paused AVPlayer surface.
struct CameraFrameView:View {
 let url:URL?
 let seconds:Double?
 let decoder:URL
 let ready:(Bool)->Void
 @StateObject private var frame=FrameImageState()
 var body:some View {
  ZStack {
   RoundedRectangle(cornerRadius:8).fill(StudioPalette.paper)
   if let image=frame.image{Image(nsImage:image).resizable().scaledToFit().accessibilityLabel("Ellenőrző képkocka")}
   else if frame.failed{Label("A kép nem olvasható",systemImage:"exclamationmark.triangle").foregroundStyle(.secondary)}
   else{ProgressView().accessibilityLabel("Képkocka betöltése")}
  }.aspectRatio(16/9,contentMode:.fit)
   .task(id:FrameRequest(url:url,seconds:seconds)){
    frame.image=nil;frame.failed=false;ready(false)
    guard let url,let seconds,seconds.isFinite,seconds>=0 else{frame.failed=true;return}
    let generator=AVAssetImageGenerator(asset:AVURLAsset(url:url))
    generator.appliesPreferredTrackTransform=true
    generator.maximumSize=CGSize(width:960,height:540)
    generator.requestedTimeToleranceBefore = .zero
    generator.requestedTimeToleranceAfter = .zero
    do{
     let result=try await generator.image(at:CMTime(seconds:seconds,preferredTimescale:60000))
     guard !Task.isCancelled else{return}
     frame.image=NSImage(cgImage:result.image,size:NSSize(width:result.image.width,height:result.image.height))
     ready(true)
    }catch{
     guard !Task.isCancelled else{return}
     // Certain HEVC MOV edit lists work in FFmpeg but are rejected by
     // AVFoundation's still generator. Decode only one local frame, not a render.
     let data=await Task.detached(priority:.userInitiated){
      Self.fallback(decoder:decoder,source:url,seconds:seconds)
     }.value
     guard !Task.isCancelled else{return}
     if let data,let bitmap=NSImage(data:data),bitmap.isValid{
      frame.image=bitmap;ready(true)
     }else{frame.failed=true}
    }
   }
 }
 nonisolated static func fallback(decoder:URL,source:URL,seconds:Double)->Data?{
  let task=Process();let pipe=Pipe()
  task.executableURL=decoder
  task.arguments=["-nostdin","-v","error","-timelimit","15","-ss",String(format:"%.6f",locale:Locale(identifier:"en_US_POSIX"),seconds),"-i",source.path,"-map","0:v:0","-frames:v","1","-vf","scale=960:540:force_original_aspect_ratio=decrease","-f","image2pipe","-c:v","png","-"]
  task.standardOutput=pipe;task.standardError=FileHandle.nullDevice
  do{
   try task.run()
   let data=pipe.fileHandleForReading.readDataToEndOfFile()
   task.waitUntilExit()
   return task.terminationStatus==0 && !data.isEmpty ? data:nil
  }catch{return nil}
 }
}
/// Visual review at a corresponding reference instant; no modification until explicit save.
struct CameraReview:View {
 let project:Project
 let plan:EditPlan
 let line:CaptionLine
 let pairs:[CameraSync]
 let folder:URL
 let decoder:URL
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
    VStack(alignment:.leading){Text("Eredeti kamera").font(.headline);CameraFrameView(url:reference.map{folder.appendingPathComponent($0.path)},seconds:referenceTime,decoder:decoder,ready:{form.leftReady=$0})}
    VStack(alignment:.leading){Text("Másik kamera").font(.headline);CameraFrameView(url:alternative.map{folder.appendingPathComponent($0.path)},seconds:alternateTime,decoder:decoder,ready:{form.rightReady=$0})}
   }.frame(height:230)
   HStack{Text("Jeleneten belüli hely");Slider(value:$form.position,in:0.1...0.9);Text(String(format:"%.1f mp",line.start+(line.end-line.start)*form.position)).monospacedDigit()}
   if !intervalCovered{Label("A teljes mondat nincs mindkét felvételen. Válassz másik jelenetet.",systemImage:"exclamationmark.triangle").foregroundStyle(.orange)}
   Toggle("Ellenőriztem, hogy ugyanazt a jelenetet látom.",isOn:$form.verified).disabled(alternateTime==nil || !intervalCovered || !form.leftReady || !form.rightReady)
   HStack{
    Button("Mégsem"){dismiss()}.keyboardShortcut(.cancelAction)
    Spacer()
    Button("Eredeti kamerakép visszaállítása"){apply(plan.asset)}
    Button("Másik kép alkalmazása"){apply(form.choice)}.buttonStyle(.borderedProminent).disabled(!form.verified || !intervalCovered || alternateTime==nil || !form.leftReady || !form.rightReady)
   }
  }.padding(24).frame(width:800).background(StudioPalette.canvas)
   .onAppear{form.choice=candidates.first?.id ?? ""}
   .onChange(of:form.choice){_,_ in form.verified=false;form.rightReady=false}
   .onChange(of:form.position){_,_ in form.verified=false;form.leftReady=false;form.rightReady=false}
 }
}

/// Show the same sampled instant from both cameras before choosing the main audio.
/// Pair anchors are expressed in the second stream's clock.
struct InitialSyncReview:View {
 let picture:Asset
 let audio:Asset
 let pair:CameraSync
 let folder:URL
 let decoder:URL
 let changed:(Bool)->Void
 @StateObject private var players=CameraReviewState()

 private var times:[(Double,Double)] {
  guard let d=pair.drift,let offset=pair.offsetSeconds,d.isFinite,offset.isFinite,abs(d)<=0.005 else{return []}
  return (pair.points ?? []).compactMap{point in
   guard point.count==3,point[0].isFinite else{return nil}
   // A small positive offset within each correlation window avoids the edge.
   let t=point[0]+0.5
   let first=t*(1+d)+offset
   let (p,a)=pair.first==picture.id ? (first,t):(t,first)
   guard p>=0,p<picture.duration,a>=0,a<audio.duration else{return nil}
   return (p,a)
  }
 }
 var body:some View {
  VStack(alignment:.leading,spacing:9){
   Text("Ugyanaz a jelenet két kamerán").font(.headline)
   if times.count==3 {
    HStack(spacing:8){
     VStack(alignment:.leading){Text("A · "+picture.name).font(.caption.weight(.medium));CameraFrameView(url:folder.appendingPathComponent(picture.path),seconds:times[players.anchor].0,decoder:decoder,ready:{players.leftReady=$0;updateReadiness()})}
     VStack(alignment:.leading){Text("B · "+audio.name).font(.caption.weight(.medium));CameraFrameView(url:folder.appendingPathComponent(audio.path),seconds:times[players.anchor].1,decoder:decoder,ready:{players.rightReady=$0;updateReadiness()})}
    }.frame(maxHeight:200)
    Picker("Ellenőrzési pont",selection:$players.anchor){
     ForEach(0..<times.count,id:\.self){i in Text("Jelenet \(i+1)").tag(i)}
    }.pickerStyle(.segmented)
    Text("Betöltött ellenőrzőpontok: \(players.seen.count)/3. Válassz a kép élessége, fény és beállítás alapján.").font(.caption).foregroundStyle(.secondary)
   }else{Label("A három képi ellenőrzőpont nem áll rendelkezésre.",systemImage:"exclamationmark.triangle").foregroundStyle(.orange)}
  }
  .onChange(of:players.anchor){_,_ in players.leftReady=false;players.rightReady=false;changed(false)}
  .onDisappear{changed(false)}
 }
 private func updateReadiness(){
  let ready=players.leftReady && players.rightReady
  if ready{players.seen.insert(players.anchor)}
  changed(ready && players.seen.count==3)
 }
}

@MainActor struct InitialCameraSelection:View {
 @ObservedObject var model:StudioModel
 let project:Project
 let folder:URL
 let decoder:URL
 private var picture:Asset?{project.assets.first{$0.id==model.pictureChoice}}
 private var audio:Asset?{project.assets.first{$0.id==model.audioChoice}}
 private var pair:CameraSync?{
  guard let p=picture,let a=audio,p.id != a.id else{return nil}
  return model.cameraPairs().first{($0.first==p.id && $0.second==a.id)||($0.second==p.id && $0.first==a.id)}
 }
 var body:some View{
  if let picture,let audio,let pair{
   let identity=[picture.id,audio.id,project.analysis?.path ?? ""].joined(separator:":")
   InitialSyncReview(picture:picture,audio:audio,pair:pair,folder:folder,decoder:decoder,changed:{ready in
    model.syncFramesReady=ready
    if !ready{model.syncConfirmed=false}
   }).id(identity)
  }
 }
}

struct GroupCoverageSummary:View {
 let coverage:[GroupCoverage]
 let assets:[Asset]
 var body:some View {
  VStack(alignment:.leading,spacing:7){
   Text("Darabolt kamera szinkronlefedettsége").font(.headline)
   ForEach(Array(coverage.enumerated()),id:\.offset){_,c in
    let name=assets.first(where:{$0.id==c.reference})?.name ?? "Referencia"
    VStack(alignment:.leading,spacing:3){
     Text(name+" · \(c.intervals.count)/\(c.group.count) illeszkedő klip").font(.callout.weight(.medium))
     if c.withinOneFrame{Label("A becsült közös idővonalon nincs egy képkockánál nagyobb kliphatár-eltérés.",systemImage:"checkmark.circle")}
     else{Label("Hiányzó vagy eltérő kliphatárok – külön ellenőrzés szükséges.",systemImage:"exclamationmark.triangle").foregroundStyle(.orange)}
     if let maxGap=c.gapMilliseconds.map({abs($0)}).max(){Text("Legnagyobb becsült határeltérés: \(maxGap) ms").font(.caption).foregroundStyle(.secondary)}
    }
   }
   Text("A hangbecslés nem egyesíti a felvételeket; a folytonosságot meg kell nézni.").font(.caption).foregroundStyle(.secondary)
  }
 }
}
