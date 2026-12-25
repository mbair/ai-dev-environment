import SwiftUI
import CryptoKit
import AppKit
import Combine

private struct StudioFile:Identifiable,Sendable {
 let url:URL
 let label:String
 let bytes:Int?
 var id:URL{url}
 var icon:String{
  switch url.pathExtension.lowercased(){
  case "mov","mp4","m4v","mts":return "film"
  case "srt":return "captions.bubble"
  case "tsv":return "tag"
  case "txt":return "doc.text"
  default:return "photo"
  }
 }
}
private struct FileGroup:Identifiable,Sendable {
 let id:String
 let files:[StudioFile]
}
private struct ProjectInventory:Sendable {
 var sources=[FileGroup]()
 var outputs=[FileGroup]()
 var warnings=[String]()
 static func scan(_ root:URL,_ cut:LegacyCut?)->Self{
  var result=Self()
  let base=root.resolvingSymlinksInPath()
  func item(_ u:URL,_ label:String)->StudioFile {
   let values=try? u.resourceValues(forKeys:[.fileSizeKey,.isRegularFileKey])
   let valid=u.resolvingSymlinksInPath().path.hasPrefix(base.path+"/") && values?.isRegularFile==true
   return StudioFile(url:u,label:label,bytes:valid ? values?.fileSize:nil)
  }
  func list(_ path:String)->[StudioFile]{
   let folder=root.appendingPathComponent(path)
   guard FileManager.default.fileExists(atPath:folder.path) else{return []}
   guard folder.resolvingSymlinksInPath().path.hasPrefix(base.path+"/"),
         let urls=try? FileManager.default.contentsOfDirectory(at:folder,includingPropertiesForKeys:[.fileSizeKey,.isRegularFileKey],options:.skipsHiddenFiles) else{
    result.warnings.append(path);return []
   }
   let types=["mp4","mov","mts","m4v","heic","heif","jpg","jpeg","png","webp"]
   return urls.filter{types.contains($0.pathExtension.lowercased())}.sorted{$0.lastPathComponent.localizedStandardCompare($1.lastPathComponent) == .orderedAscending}.map{item($0,"")}
  }
  for (path,title) in [("01-Szembol","iPhone · szemből"),("01-Olympus","Olympus"),("02-Felulrol","Felülnézet"),("03-Blokkok","Blokkfotók"),("03-Blokkok/dm","dm · képernyőképek")]{
   let files=list(path)
   if !files.isEmpty{result.sources.append(FileGroup(id:title,files:files))}
  }
  if let c=cut,c.project==root{
   let store=c.metadataStore
   var youtube=[item(c.thumbnail,"Indexkép")]
   if let saved=try? store.load(),saved.edited{
    youtube.append(StudioFile(url:store.draft,label:"Aktív adatlap",bytes:saved.text.utf8.count))
    if !saved.original.isEmpty{youtube.append(item(store.original,"Eredeti"))}
   }else if store.active==store.draft {
    result.warnings.append("A mentett adatlap nem olvasható.")
   }else{youtube.append(item(store.original,"Adatlap"))}
   result.outputs=[
    FileGroup(id:"Végleges 4K60",files:[item(c.final,"Videó"),item(c.finalSrt,"Magyar felirat")]),
    FileGroup(id:"YouTube",files:youtube),
    FileGroup(id:"Előzetes",files:[item(c.url,"Videó"),item(c.subtitle,"Magyar felirat"),item(c.url.deletingLastPathComponent().appendingPathComponent("Arak-v\(c.id).tsv"),"Árak")])]
   let variants=list("YouTube/Valtozatok-v\(c.id)")
   if !variants.isEmpty{result.outputs.append(FileGroup(id:"Indexképváltozatok",files:variants))}
  }
  return result
 }
}
private final class FileListState:ObservableObject{
 @Published var inventory:ProjectInventory?
 @Published var refresh=0
 @Published var showOutputs=false
 @Published var error=""
}
struct ProjectFiles:View {
 @ObservedObject var model:StudioModel
 let project:URL
 let cut:LegacyCut?
 let versions:[LegacyCut]
 let select:(LegacyCut)->Void
 let compact:Bool
 @StateObject private var state=FileListState()
 private func group(_ g:FileGroup)->some View {
  Card{VStack(alignment:.leading,spacing:6){
   Text(g.id+" · "+String(g.files.count)).font(.headline)
   ForEach(g.files){file in
    HStack(spacing:8){
     Image(systemName:file.icon).foregroundStyle(StudioPalette.rose).frame(width:18)
     if !file.label.isEmpty{Text(file.label).font(.caption).foregroundStyle(.secondary)}
     Button(file.url.lastPathComponent){
      if !NSWorkspace.shared.open(file.url){state.error="Nem sikerült megnyitni a fájlt."}
     }.buttonStyle(.plain).foregroundStyle(StudioPalette.rose).lineLimit(1).truncationMode(.middle).help(file.url.lastPathComponent).disabled(file.bytes==nil)
     Spacer(minLength:2)
     if let n=file.bytes{
      Text(ByteCountFormatter.string(fromByteCount:Int64(n),countStyle:.file)).font(.caption).foregroundStyle(.secondary)
      Button{NSWorkspace.shared.activateFileViewerSelecting([file.url])}label:{Image(systemName:"folder")}.buttonStyle(.borderless).help("Mutasd a Finderben").accessibilityLabel("Mutasd a Finderben: "+file.url.lastPathComponent)
     }else{Text("Nem érhető el").font(.caption).foregroundStyle(.secondary)}
    }.frame(minHeight:22)
   }
  }}
 }
 var body:some View {
  VStack(alignment:.leading,spacing:10){
   HStack{
    Label("Felvételek és képek",systemImage:"photo.stack").font(.headline)
    if let c=cut{
     Picker("Videóverzió",selection:Binding(get:{c.id},set:{id in if let next=versions.first(where:{$0.id==id}){select(next)}})){
      ForEach(versions){v in Text("v\(v.id)"+(v==versions.first ? " · legfrissebb":"")).tag(v.id)}
     }.frame(width:210)
    }
    Spacer()
    Button("Frissítés"){state.refresh+=1}
    Button("Projektmappa megnyitása"){NSWorkspace.shared.open(project)}
   }
   if !state.error.isEmpty{Text(state.error).foregroundStyle(.orange)}
   if let data=state.inventory{
    if !data.warnings.isEmpty{Text("Nem olvasható: "+data.warnings.joined(separator:", "))}
    let title=cut.map{"v\($0.id) · Elkészült fájlok"} ?? "Nincs előzetes"
    if compact {
     if !data.outputs.isEmpty {
      DisclosureGroup(isExpanded:$state.showOutputs){
       LazyVGrid(columns:[GridItem(.flexible()),GridItem(.flexible())],alignment:.leading,spacing:10) {
        ForEach(data.outputs){g in group(g)}
       }
      } label:{
       Label(title,systemImage:"folder").font(.headline)
      }.padding(10).background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:10))
     }
     SourceBoard(model:model).id(state.refresh)
    }else{
     HStack(alignment:.top,spacing:16){
      SourceBoard(model:model).id(state.refresh).frame(maxWidth:.infinity,alignment:.leading)
      VStack(alignment:.leading,spacing:8){
       Text(title).font(.headline)
       ForEach(data.outputs){g in group(g)}
      }.frame(minWidth:300,idealWidth:355,maxWidth:420,alignment:.leading)
     }
    }
   }else{ProgressView("Fájlok beolvasása…")}
  }.task(id:state.refresh){
   state.error=""
   let dir=project,version=cut
   let data=await Task.detached{ProjectInventory.scan(dir,version)}.value
   if !Task.isCancelled,model.legacyURL==dir,model.cut==version{
    model.showOriginals(data.sources.flatMap{group in group.files.map{file in
     SourceMaterial(url:file.url,name:file.url.lastPathComponent,section:group.id,
                    bytes:file.bytes.map(Int64.init),pending:false)
    }})
    state.inventory=data
   }
  }
 }
}

import AVFoundation

struct HaulProgress:Equatable,Sendable {
 let cut:LegacyCut
 let videos:Int
 let photos:Int
 let preview:Bool
 let subtitles:Bool
 let final:Bool
 let seconds:Double
 let finalSubtitles:Bool
 let image:Bool
 let sheet:MetadataStore.Snapshot?
 let metadataIssue:String?
 var metadata:Bool{sheet != nil && metadataIssue==nil}
 var metadataFile:URL{sheet?.edited == true ? cut.metadataStore.draft:cut.metadataStore.original}
 let stamp:[String]
 let planStamp:String
 func playbackStamp(final:Bool)->[String] {
  let index=final ? 2:0
  return [stamp[index],stamp[index+1],planStamp]
 }
 var packagePresent:Bool{final && finalSubtitles && image && metadata}

 static func read(_ c:LegacyCut?,previous:Self?) async -> Self? {
  guard let c else{return nil}
  let inventory=ProjectInventory.scan(c.project,c)
  let files=inventory.sources.flatMap{$0.files}.filter{($0.bytes ?? 0)>0}
  let videos=files.filter{$0.icon=="film"}.count
  let sheet:MetadataStore.Snapshot?
  let readError:String?
  do{sheet=try c.metadataStore.load();readError=nil}
  catch{sheet=nil;readError=error.localizedDescription}
  let urls=[c.url,c.subtitle,c.final,c.finalSrt,c.thumbnail]
  let dir=c.project.resolvingSymlinksInPath().path+"/"
  func identity(_ url:URL) -> String {
   guard url.resolvingSymlinksInPath().path.hasPrefix(dir),
         let a=try? FileManager.default.attributesOfItem(atPath:url.path),
         a[.type] as? FileAttributeType == .typeRegular,
         let n=a[.size] as? NSNumber,n.int64Value>0,
         let modified=a[.modificationDate] as? Date else{return ""}
   return "\(a[.systemFileNumber] ?? 0)-\(n)-\(modified.timeIntervalSince1970)"
  }
  var stamp=urls.map(identity)
  let planStamp=identity(ReviewMark.planURL(project:c.project,version:c.id))
  // Detect same-size edits as well as a switch from the original to a local copy.
  let savedText=sheet?.text ?? ""
  let digest=SHA256.hash(data:Data(savedText.utf8)).map{String(format:"%02x",$0)}.joined()
  stamp.append(readError ?? ((sheet?.edited == true ? "draft-":"original-")+digest))
  if let old=previous,old.cut==c,old.stamp==stamp,old.planStamp==planStamp,old.sheet==sheet,old.videos==videos,old.photos==files.count-videos{return old}
  var valid=false,seconds=0.0
  if !stamp[2].isEmpty{
   let movie=AVURLAsset(url:c.final)
   if let video=try? await movie.loadTracks(withMediaType:.video).first,
      let size=try? await video.load(.naturalSize),let fps=try? await video.load(.nominalFrameRate),
      let audio=try? await movie.loadTracks(withMediaType:.audio),!audio.isEmpty,
      let d=try? await movie.load(.duration).seconds,d.isFinite,d>0{
    valid=size==CGSize(width:3840,height:2160) && abs(fps-60)<0.1
    seconds=d
   }
  }
  let issue=readError ?? EditMetadata(savedText).issue(duration:seconds>0 ? seconds:nil)
  return Self(cut:c,videos:videos,photos:files.count-videos,preview:!stamp[0].isEmpty,subtitles:!stamp[1].isEmpty,final:valid,seconds:seconds,finalSubtitles:!stamp[3].isEmpty,image:!stamp[4].isEmpty,sheet:sheet,metadataIssue:issue,stamp:stamp,planStamp:planStamp)
 }
}

struct HaulProgressView:View {
 let current:HaulProgress
 private func row(_ label:String,_ ok:Bool)->some View {
  HStack{Status(title:label,good:ok);Spacer();Text(ok ? "Megvan":"Nem elérhető").font(.callout).foregroundStyle(.secondary)}
 }
 var body:some View {
  VStack(alignment:.leading,spacing:12){
   Card{HStack{
    Label("v\(current.cut.id) · "+(current.final ? "A végleges 4K60 videó elkészült":"Nincs igazolt 4K60 videó"),systemImage:current.final ? "film":"info.circle").font(.headline)
    Spacer()
    if current.final{Text(String(format:"3840 × 2160 · 60 fps · hanggal · %d:%04.1f",Int(current.seconds)/60,current.seconds.truncatingRemainder(dividingBy:60))).monospacedDigit()}
   }}
   HStack(alignment:.top,spacing:12){
    Card{VStack(alignment:.leading,spacing:10){
     Text("Források és előzetes").font(.headline)
     Text("\(current.videos) eredeti videó · \(current.photos) blokkfotó és képernyőkép")
     row("Előzetes",current.preview)
     row("Az előzetes magyar felirata",current.subtitles)
    }}
    Card{VStack(alignment:.leading,spacing:10){
     Text("Helyi YouTube-csomag").font(.headline)
     row("Végleges magyar SRT",current.finalSubtitles)
     row("Indexkép",current.image)
     row("Cím és leírás fájlja",current.metadata)
    }}
   }
   Text("A korábbi projekt állapotát a helyi fájlok alapján mutatjuk. A csomag ellenőrzését és a YouTube-állapotot a Közzététel lapon találod.").font(.callout).foregroundStyle(.secondary)
  }
 }
}
