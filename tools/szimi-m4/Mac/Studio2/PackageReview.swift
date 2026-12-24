import SwiftUI
import AppKit

struct DraftImage:Decodable,Identifiable,Equatable {let path:String;let seconds:Double;let sha256:String;let kind:String?;var id:String{path}}
struct LocalPackage:Decodable,Identifiable,Equatable {let id:String;let revision:Int;let title:String;let description:String;let chapters:String;let images:[DraftImage];let chosen:Int;let technicalOnly:Bool;let titleAlternatives:[String]?;let suggestionNote:String?;let brandKey:String?;let previousChapters:String?;let metadataPath:String?;let thumbnailPath:String?}
final class PackageForm:ObservableObject {
 @Published var title=""
 @Published var description=""
 @Published var chapters=""
 @Published var chosen=0
 var original:LocalPackage?
 @Published var discarding=false
 var size:Int{description.unicodeScalars.count+2+chapters.unicodeScalars.count}
 var invalid:Bool{title.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty || title.contains("\n") || title.unicodeScalars.count>100 || description.unicodeScalars.count>4500 || size>5000}
 var changed:Bool{
  guard let original else{return false}
  return original.title != title || original.description != description || original.chapters != chapters || original.chosen != chosen
 }
}
struct PackageReviewView:View {
 let folder:URL;let draft:LocalPackage;let signature:String;let saving:Bool;let message:String;let onSave:(String,String,String,Int,LocalPackage)->Void;let onClose:()->Void
 @StateObject private var form=PackageForm()
 var body:some View {
  VStack(alignment:.leading,spacing:14){
   Text("YouTube-adatlap szerkesztése").font(.title2.bold())
   Label("Helyi piszkozat · nincs feltöltés",systemImage:"lock.shield").foregroundStyle(.secondary)
   HStack(alignment:.top,spacing:18){
    VStack(alignment:.leading,spacing:8){
     if draft.images.indices.contains(form.chosen),let img=NSImage(contentsOf:folder.appendingPathComponent(draft.images[form.chosen].path)){Image(nsImage:img).resizable().aspectRatio(16/9,contentMode:.fit).clipShape(RoundedRectangle(cornerRadius:10))}
     Text(form.title).font(.headline)
     Text("Beauty by Szimi").font(.caption).foregroundStyle(.secondary)
     LazyVGrid(columns:Array(repeating:GridItem(.flexible(),spacing:6),count:3),spacing:8){ForEach(Array(draft.images.enumerated()),id:\.offset){i,img in Button{form.chosen=i}label:{VStack(spacing:4){if let ns=NSImage(contentsOf:folder.appendingPathComponent(img.path)){Image(nsImage:ns).resizable().aspectRatio(16/9,contentMode:.fit).clipShape(RoundedRectangle(cornerRadius:5))};Text((img.kind=="brand" ? "Arculat · ":"")+String(format:"%.1f mp",img.seconds)).font(.caption);if form.chosen==i{Image(systemName:"checkmark.circle.fill").foregroundStyle(.green)}}}.buttonStyle(.plain)}}
     Text("Eredeti képkockák és az elérhető arculati javaslatok. A választott indexképet mentéskor rögzítjük.").font(.caption).foregroundStyle(.secondary)
    }.frame(width:330)
    VStack(alignment:.leading,spacing:8){
     Text("Cím").font(.headline);TextField("Videó címe",text:$form.title).textFieldStyle(.roundedBorder)
     Text("\(form.title.unicodeScalars.count)/100").font(.caption).foregroundStyle(form.title.unicodeScalars.count>100 ? Color.orange : Color.secondary)
     if let choices=draft.titleAlternatives,choices.count>1{Menu("Címjavaslatok"){ForEach(choices,id:\.self){title in Button(title){form.title=title}}}}
     if let note=draft.suggestionNote{Text(note).font(.caption).foregroundStyle(.secondary)}
     HStack{Text("Leírás").font(.headline);Spacer();SignatureInsert(signature:signature,text:$form.description)};TextEditor(text:$form.description).scrollContentBackground(.hidden).background(StudioPalette.paper).frame(height:110).border(.secondary.opacity(0.25))
     Text("Fejezetek").font(.headline);TextEditor(text:$form.chapters).scrollContentBackground(.hidden).background(StudioPalette.paper).frame(height:90).border(.secondary.opacity(0.25))
     if let old=draft.previousChapters,!old.isEmpty{DisclosureGroup("Korábbi fejezetek (eltérő idővonal)"){Text(old).font(.caption).textSelection(.enabled).frame(maxHeight:90)}}
     Text("Példa: 0:00 Bevezetés. A piszkozat menthető nélkülük, de a jelenlegi YouTube-feltöltő legalább három, egyenként tíz másodperces fejezetet igényel.").font(.caption).foregroundStyle(.secondary)
    }
   }
   if !message.isEmpty{Text(message).font(.callout).foregroundStyle(StudioPalette.rose).lineLimit(3).textSelection(.enabled)}
   HStack{
    Button("Mégsem"){if form.changed{form.discarding=true}else{onClose()}}.keyboardShortcut(.cancelAction)
    Spacer()
    Text("Leírás \(form.description.unicodeScalars.count)/4500 · Fejezetekkel \(form.size)/5000")
     .font(.caption.monospacedDigit()).foregroundStyle(form.invalid ? StudioPalette.rose:Color.secondary)
    Button(saving ? "Mentés…":"Piszkozat mentése"){
     if let original=form.original{onSave(form.title,form.description,form.chapters,form.chosen,original)}
    }.buttonStyle(.borderedProminent).disabled(form.invalid || form.original==nil)
   }
  }.padding(24).frame(width:830).background(StudioPalette.canvas).disabled(saving).interactiveDismissDisabled(saving || form.changed)
   .confirmationDialog("Elveted a módosításokat?",isPresented:$form.discarding,titleVisibility:.visible){
    Button("Elvetés",role:.destructive,action:onClose)
    Button("Szerkesztés folytatása",role:.cancel){}
   }
   .onAppear{guard form.original==nil else{return};form.original=draft;form.title=draft.title;form.description=draft.description;form.chapters=draft.chapters;form.chosen=draft.chosen}
 }
}
