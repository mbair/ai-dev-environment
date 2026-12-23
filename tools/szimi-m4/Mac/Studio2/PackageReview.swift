import SwiftUI
import AppKit

struct DraftImage:Decodable,Identifiable,Equatable {let path:String;let seconds:Double;let sha256:String;var id:String{path}}
struct LocalPackage:Decodable,Identifiable,Equatable {let id:String;let revision:Int;let title:String;let description:String;let chapters:String;let images:[DraftImage];let chosen:Int;let technicalOnly:Bool}
final class PackageForm:ObservableObject {
 @Published var title=""
 @Published var description=""
 @Published var chapters=""
 @Published var chosen=0
}
struct PackageReviewView:View {
 let folder:URL;let draft:LocalPackage;let onSave:(String,String,String,Int)->Void;let onClose:()->Void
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
     HStack{ForEach(Array(draft.images.enumerated()),id:\.offset){i,img in Button{form.chosen=i}label:{VStack(spacing:4){if let ns=NSImage(contentsOf:folder.appendingPathComponent(img.path)){Image(nsImage:ns).resizable().aspectRatio(16/9,contentMode:.fit).clipShape(RoundedRectangle(cornerRadius:5))};Text(String(format:"%.1f mp",img.seconds)).font(.caption);if form.chosen==i{Image(systemName:"checkmark.circle.fill").foregroundStyle(.green)}}}.buttonStyle(.plain)}}
     Text("Három változatlan videóképkocka. A kész, márkázott indexkép még nincs jóváhagyva.").font(.caption).foregroundStyle(.secondary)
    }.frame(width:330)
    VStack(alignment:.leading,spacing:8){
     Text("Cím").font(.headline);TextField("Videó címe",text:$form.title).textFieldStyle(.roundedBorder)
     Text("\(form.title.count)/100").font(.caption).foregroundStyle(form.title.count>100 ? Color.orange : Color.secondary)
     Text("Leírás").font(.headline);TextEditor(text:$form.description).frame(height:110).border(.secondary.opacity(0.25))
     Text("Fejezetek (opcionális)").font(.headline);TextEditor(text:$form.chapters).frame(height:90).border(.secondary.opacity(0.25))
     Text("Példa: 0:00 Bevezetés. A nyilvános fejezetekhez legalább három, egyenként tíz másodperces rész kell.").font(.caption).foregroundStyle(.secondary)
    }
   }
   HStack{Button("Mégsem",action:onClose);Spacer();Button("Piszkozat mentése"){onSave(form.title,form.description,form.chapters,form.chosen)}.buttonStyle(.borderedProminent).disabled(form.title.trimmingCharacters(in:.whitespaces).isEmpty || form.title.count>100)}
  }.padding(24).frame(width:830).onAppear{form.title=draft.title;form.description=draft.description;form.chapters=draft.chapters;form.chosen=draft.chosen}
 }
}
