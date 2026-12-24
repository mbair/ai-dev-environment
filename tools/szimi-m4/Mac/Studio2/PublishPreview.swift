import SwiftUI
import AVKit
import Combine

private struct PreviewPoint:Identifiable {
 let id:Int
 let title:String
}
private final class PreviewOptions:ObservableObject {
 @Published var point:PreviewPoint?
 @Published var showText=false
 @Published var showFiles=false
}
private struct ChapterPlayback:View {
 let point:PreviewPoint
 let file:URL
 let close:()->Void
 @StateObject private var session=BrandedSession()
 private let lines:[CaptionLine]
 init(point:PreviewPoint,cut:LegacyCut,close:@escaping ()->Void){
  self.point=point;self.file=cut.final;self.close=close
  lines=CaptionLine.parse((try? String(contentsOf:cut.finalSrt,encoding:.utf8)) ?? "")
 }
 var body:some View {
  VStack(spacing:12){
   HStack{
    Label(point.title,systemImage:"film").font(.headline).lineLimit(2)
    Spacer()
    Button("Bezárás",action:close).keyboardShortcut(.cancelAction)
   }
   NativePlayer(player:session.player).aspectRatio(16/9,contentMode:.fit)
    .clipShape(RoundedRectangle(cornerRadius:10))
   Text(lines.first{$0.start<=session.position && session.position<$0.end}?.text ?? " ")
    .font(.headline).multilineTextAlignment(.center).frame(minHeight:38)
  }.padding(16).frame(width:800).background(StudioPalette.paper)
  .onAppear{
   session.open(file)
   session.player.seek(to:CMTime(seconds:Double(point.id),preferredTimescale:600),toleranceBefore:.zero,toleranceAfter:.zero)
  }.onDisappear{session.stop()}
 }
}

struct PublishPreview:View {
 let cut:LegacyCut
 let summary:HaulProgress?
 let image:NSImage?
 let metadata:PublishMetadata
 let original:String
 let width:CGFloat
 @StateObject private var options=PreviewOptions()
 private let rose=StudioPalette.rose
 private var playable:Bool{summary?.final == true}
 private var length:String {
  let s=Int(summary?.seconds ?? 0)
  return String(format:"%d:%02d",s/60,s%60)
 }
 private var cover:some View {
  Button{options.point=PreviewPoint(id:0,title:"v\(cut.id) · Végleges videó")}label:{
   Color.secondary.opacity(0.08).aspectRatio(16/9,contentMode:.fit)
    .overlay{
     if let image{Image(nsImage:image).resizable().scaledToFit()}
     else{Label("Hiányzik az indexkép",systemImage:"photo").font(.callout)}
    }
    .overlay(alignment:.bottomTrailing){
     if playable{
      HStack(spacing:5){Image(systemName:"play.fill").font(.caption2);Text(length).monospacedDigit()}
       .font(.callout.bold()).foregroundStyle(.white).padding(.horizontal,8).padding(.vertical,4)
       .background(.black.opacity(0.8),in:RoundedRectangle(cornerRadius:6)).padding(8)
     }
    }
    .clipShape(RoundedRectangle(cornerRadius:11)).contentShape(Rectangle())
  }.buttonStyle(.plain).disabled(!playable).accessibilityLabel("Végleges videó megnyitása").help("Végleges videó megnyitása")
 }
 private func asset(_ title:String,_ icon:String,_ url:URL)->some View {
  let bytes=(try? url.resourceValues(forKeys:[.fileSizeKey]).fileSize) ?? 0
  return HStack(spacing:9){
   Image(systemName:icon).foregroundStyle(rose).frame(width:20)
   VStack(alignment:.leading,spacing:2){
    Text(title).font(.headline)
    Text(url.lastPathComponent).font(.caption).textSelection(.enabled).foregroundStyle(.secondary)
   }
   Spacer()
   if bytes>0{
    Text(ByteCountFormatter.string(fromByteCount:Int64(bytes),countStyle:.file)).font(.callout)
    Button{NSWorkspace.shared.activateFileViewerSelecting([url])}label:{Image(systemName:"folder")}
     .help("Mutasd a Finderben").accessibilityLabel(title+" a Finderben")
   }else{Text("Hiányzik").foregroundStyle(rose)}
  }
 }
 private var files:some View {
  VStack(alignment:.leading,spacing:14){
   Text("Feltöltési csomag · v\(cut.id)").font(.title3.bold())
   asset("Végleges videó","film",cut.final)
   asset("Magyar felirat","captions.bubble",cut.finalSrt)
   asset("Indexkép","photo",cut.thumbnail)
   asset("Cím, leírás és fejezetek","doc.text",cut.metadata)
  }.padding(18).frame(width:410).background(StudioPalette.paper)
 }
 private var hero:some View {
  HStack(alignment:.center,spacing:18){
   cover.frame(width:min(width*0.43,350))
   VStack(alignment:.leading,spacing:10){
    HStack(spacing:7){
     Text("v\(cut.id)").font(.callout.bold()).foregroundStyle(rose)
      .padding(.horizontal,8).padding(.vertical,3).background(StudioPalette.secondarySurface,in:Capsule())
     if playable{Text("4K60").font(.callout.weight(.semibold))}
     if summary?.finalSubtitles==true{Label("Magyar",systemImage:"captions.bubble").font(.callout)}
    }.foregroundStyle(.secondary)
    Text(metadata.title.isEmpty ? "A cím még hiányzik" : metadata.title)
      .font(.system(size:width<615 ? 17:20,weight:.bold,design:.serif))
      .fixedSize(horizontal:false,vertical:true).textSelection(.enabled)
    Button{options.showFiles=true}label:{Label("Csomag fájljai",systemImage:"folder")}
      .buttonStyle(.plain).foregroundStyle(rose).popover(isPresented:$options.showFiles){files}
   }.frame(maxWidth:.infinity,alignment:.leading)
  }
 }
 private var descriptionSection:some View {
  VStack(alignment:.leading,spacing:7){
   HStack{
    Text("Leírás · részlet").font(.headline)
    Spacer()
    Button{options.showText=true}label:{Label("Teljes adatlap",systemImage:"arrow.up.left.and.arrow.down.right")}
     .buttonStyle(.plain).foregroundStyle(rose).disabled(original.isEmpty)
   }
   Text(metadata.description.components(separatedBy:"\n\n").first(where:{!$0.isEmpty}) ?? "Nincs mentett leírás.")
    .font(.body).lineSpacing(2).lineLimit(4).textSelection(.enabled).foregroundStyle(.primary.opacity(0.83))
  }
 }
 private func chapter(_ ch:PublishMetadata.Chapter)->some View {
  let available=playable && Double(ch.seconds)<(summary?.seconds ?? 0)
  return Button{options.point=PreviewPoint(id:ch.seconds,title:ch.timestamp+"   "+ch.title)}label:{
   HStack(alignment:.firstTextBaseline,spacing:9){
    Text(ch.timestamp).font(.system(size:12,weight:.semibold,design:.monospaced))
      .foregroundStyle(rose).padding(.horizontal,6).padding(.vertical,3)
      .background(StudioPalette.secondarySurface,in:RoundedRectangle(cornerRadius:5))
    Text(ch.title).font(.callout).multilineTextAlignment(.leading).fixedSize(horizontal:false,vertical:true)
   }.frame(maxWidth:.infinity,minHeight:26,alignment:.leading).contentShape(Rectangle())
  }.buttonStyle(.plain).disabled(!available)
   .help(available ? "Ugrás a végleges videóban · "+ch.timestamp:"A jelenet nem elérhető")
 }
 private var chapterSection:some View {
  VStack(alignment:.leading,spacing:8){
   HStack{
    Text("Fejezetek · \(metadata.chapters.count)").font(.headline)
    Spacer()
    if playable{Label("Ugrás a videóban",systemImage:"play.rectangle").font(.caption).foregroundStyle(.secondary)}
   }
   if metadata.chapters.isEmpty{Text("Nincsenek időzített fejezetek.").foregroundStyle(.secondary)}
   else{
    let split=(metadata.chapters.count+1)/2
    HStack(alignment:.top,spacing:18){
     VStack(spacing:5){ForEach(metadata.chapters.prefix(split)){chapter($0)}}.accessibilityElement(children:.contain)
     if split<metadata.chapters.count{
      VStack(spacing:5){ForEach(metadata.chapters.dropFirst(split)){chapter($0)}}.accessibilityElement(children:.contain)
     }
    }
   }
  }
 }
 var body:some View {
  VStack(alignment:.leading,spacing:15){
   hero
   Divider()
   descriptionSection
   Divider()
   chapterSection
  }
  .padding(18).frame(maxWidth:.infinity,alignment:.topLeading)
  .background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:16))
  .overlay{RoundedRectangle(cornerRadius:16).strokeBorder(StudioPalette.outline)}
  .sheet(item:$options.point){point in ChapterPlayback(point:point,cut:cut){options.point=nil}}
  .sheet(isPresented:$options.showText){
   VStack(alignment:.leading,spacing:12){
    HStack{Text("YouTube-adatlap · v\(cut.id)").font(.title3.bold());Spacer();Button("Bezárás"){options.showText=false}.keyboardShortcut(.cancelAction)}
    Divider()
    ScrollView{Text(original).textSelection(.enabled).lineSpacing(3).frame(maxWidth:.infinity,alignment:.leading)}
   }.padding(20).frame(width:640,height:500).background(StudioPalette.paper)
  }
 }
}
