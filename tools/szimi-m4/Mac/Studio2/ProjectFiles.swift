import SwiftUI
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
   result.outputs=[
    FileGroup(id:"Végleges 4K60",files:[item(c.final,"Videó"),item(c.finalSrt,"Magyar felirat")]),
    FileGroup(id:"YouTube",files:[item(c.thumbnail,"Indexkép"),item(c.metadata,"Adatlap")]),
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
 @Published var error=""
}
struct ProjectFiles:View {
 let project:URL
 let cut:LegacyCut?
 let versions:[LegacyCut]
 let select:(LegacyCut)->Void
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
     }.buttonStyle(.link).lineLimit(1).truncationMode(.middle).help(file.url.lastPathComponent).disabled(file.bytes==nil)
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
    Label("Projektfájlok",systemImage:"folder").font(.headline)
    if let c=cut{
     Picker("Változat",selection:Binding(get:{c.id},set:{id in if let next=versions.first(where:{$0.id==id}){select(next)}})){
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
    HStack(alignment:.top,spacing:12){
     VStack(alignment:.leading,spacing:8){
      Text("Eredeti felvételek és képek").font(.subheadline.bold())
      if data.sources.isEmpty{Text("Nem találtam forrásfájlt a szokásos mappákban.")}
      ForEach(data.sources){g in group(g)}
     }.frame(maxWidth:.infinity,alignment:.leading)
     VStack(alignment:.leading,spacing:8){
      Text(cut.map{"v\($0.id) · Videók és kísérőfájlok"} ?? "Nincs előzetes").font(.subheadline.bold())
      ForEach(data.outputs){g in group(g)}
     }.frame(maxWidth:.infinity,alignment:.leading)
    }
   }else{ProgressView("Fájlok beolvasása…")}
  }.task(id:state.refresh){
   state.error=""
   let dir=project,version=cut
   let data=await Task.detached{ProjectInventory.scan(dir,version)}.value
   if !Task.isCancelled{state.inventory=data}
  }
 }
}
