import SwiftUI
import Combine

// The sheet holds the exact edition seen when it opened, even if a refresh
// discovers a newer draft in the background. The store compares it on save.
struct MetadataRequest:Identifiable {
 let id=UUID()
 let cut:LegacyCut
 let duration:Double?
 let snapshot:MetadataStore.Snapshot
 let fullText:Bool
}

@MainActor private final class EditorState:ObservableObject {
 @Published var fields:EditMetadata
 @Published var full:Bool
 @Published var buffer:String
 @Published var problem=""
 @Published var saving=false
 @Published var discard=false
 @Published var scrollTo:UUID?
 @Published var removed: (Int, EditMetadata.Row)?
 let request:MetadataRequest

 init(_ request:MetadataRequest){
  self.request=request
  buffer=request.snapshot.text
  let value=EditMetadata(request.snapshot.text)
  fields=value
  full=request.fullText || !value.structured
 }
 var raw:String{full ? buffer:fields.raw}
 var changed:Bool{!raw.utf8.elementsEqual(request.snapshot.text.utf8)}
 var canRestore:Bool{!request.snapshot.original.isEmpty && !raw.utf8.elementsEqual(request.snapshot.original.utf8)}
 var parsed:EditMetadata{full ? EditMetadata(buffer):fields}
 var issue:String?{parsed.issue(duration:request.duration)}

 func setMode(_ value:Bool){
  guard value != full else{return}
  if value {
   buffer=fields.raw
  }else if !buffer.utf8.elementsEqual(fields.raw.utf8){
   let data=EditMetadata(buffer)
   guard data.structured else{return}
   fields=data
   removed=nil
  }
  full=value
 }
 func restore(_ raw:String){
  fields=EditMetadata(raw)
  buffer=raw
  if !fields.structured{full=true}
  problem="";removed=nil
 }
 func insert(at index:Int){
  let row=EditMetadata.Row(timestamp:index==0 ? "00:00":"",title:"")
  fields.chapters.insert(row,at:index)
  scrollTo=row.id
 }
 func remove(_ id:UUID){
  guard let index=fields.chapters.firstIndex(where:{$0.id==id}) else{return}
  removed=(index,fields.chapters.remove(at:index))
 }
 func undoRemove(){
  guard let (index,row)=removed else{return}
  fields.chapters.insert(row,at:min(index,fields.chapters.count))
  scrollTo=row.id
  removed=nil
 }
 func save(completion:@escaping ()->Void){
  guard !saving,changed,issue==nil else{return}
  let source=request.snapshot,store=request.cut.metadataStore,text=raw
  saving=true;problem=""
  Task {
   do{
    _ = try await Task.detached(priority:.userInitiated){try store.save(text,expected:source)}.value
    completion()
   }catch{
    saving=false
    problem=error.localizedDescription
   }
  }
 }
}

struct MetadataEditor:View {
 @StateObject private var form:EditorState
 private let rose=StudioPalette.rose
 let signature:String
 let close:()->Void
 let saved:()->Void

 init(_ request:MetadataRequest,signature:String,close:@escaping ()->Void,saved:@escaping ()->Void){
  _form=StateObject(wrappedValue:EditorState(request))
  self.signature=signature;self.close=close;self.saved=saved
 }
 private func cancel(){
  guard !form.saving else{return}
  if form.changed{form.discard=true}else{close()}
 }
 private var header:some View {
  HStack(spacing:12){
   Image(systemName:"square.and.pencil").font(.title2).foregroundStyle(rose)
   Text("YouTube-adatlap · v\(form.request.cut.id)").font(.system(size:19,weight:.bold,design:.serif))
   if form.changed {Text("Nincs mentve").font(.callout).foregroundStyle(rose)}
   Spacer()
   Picker("Szerkesztési mód",selection:Binding(get:{form.full},set:{form.setMode($0)})){
    Text("Mezők").tag(false).disabled(form.full && !form.parsed.structured)
    Text("Teljes szöveg").tag(true)
   }.labelsHidden().pickerStyle(.segmented).frame(width:242)
  }
 }
 private func counter(_ size:Int,_ maximum:Int,_ unit:String)->some View {
  Text("\(size) / \(maximum) \(unit)").font(.caption.monospacedDigit())
   .foregroundStyle(size>maximum ? rose:Color.secondary)
 }
 private func textArea(_ name:String,_ text:Binding<String>)->some View {
  TextEditor(text:text)
   .font(.body).lineSpacing(2).scrollContentBackground(.hidden).padding(.vertical,7).padding(.horizontal,4)
   .background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:9))
   .overlay{RoundedRectangle(cornerRadius:9).strokeBorder(rose.opacity(0.23)).allowsHitTesting(false)}
   .accessibilityLabel(name)
 }
 private var title:some View {
  VStack(alignment:.leading,spacing:6){
   HStack{
    Text("Cím").font(.headline)
    Spacer()
    counter(form.fields.title.unicodeScalars.count,100,"karakter")
   }
   TextField("A videó címe",text:$form.fields.title).textFieldStyle(.plain)
    .font(.system(size:14,weight:.medium)).accessibilityLabel("A videó címe")
    .padding(.horizontal,10).frame(height:34).background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:9))
    .overlay{RoundedRectangle(cornerRadius:9).strokeBorder(rose.opacity(0.23)).allowsHitTesting(false)}
  }
 }
 private var descriptionFields:some View {
  VStack(alignment:.leading,spacing:7){
   Text("Leírás").font(.headline)
   textArea("Leírás",$form.fields.intro)
   HStack{Text("Elköszönés és hashtagek").font(.headline);Spacer();SignatureInsert(signature:signature,text:$form.fields.ending)}.padding(.top,5)
   textArea("Elköszönés és hashtagek",$form.fields.ending).frame(height:111)
  }.frame(width:389)
 }
 private func chapterRow(_ row:Binding<EditMetadata.Row>)->some View {
  let id=row.wrappedValue.id
  return HStack(spacing:8){
   TextField("00:00",text:row.timestamp).font(.system(size:12,weight:.semibold,design:.monospaced))
    .foregroundStyle(rose).multilineTextAlignment(.center).frame(width:62,height:27)
    .background(StudioPalette.secondarySurface,in:RoundedRectangle(cornerRadius:6))
    .accessibilityLabel("Fejezet kezdete · "+row.wrappedValue.title)
   TextField("Fejezet címe",text:row.title).font(.body)
    .accessibilityLabel("Fejezet címe · "+row.wrappedValue.timestamp)
   Menu{
    Button("Új fejezet ez alá"){
     if let i=form.fields.chapters.firstIndex(where:{$0.id==id}){form.insert(at:i+1)}
    }
    Button("Fejezet eltávolítása"){form.remove(id)}
   }label:{Image(systemName:"ellipsis.circle").frame(width:22,height:26)}
    .menuStyle(.borderlessButton).menuIndicator(.hidden).fixedSize()
    .accessibilityLabel("Fejezet műveletei · "+row.wrappedValue.timestamp)
  }.textFieldStyle(.plain).padding(.horizontal,5).frame(height:32)
   .background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:8))
 }
 private var chapterFields:some View {
  VStack(alignment:.leading,spacing:7){
   HStack{
    Text("Fejezetek · \(form.fields.chapters.count)").font(.headline)
    Spacer()
    if form.removed != nil{
     Button("Visszavonás"){form.undoRemove()}.buttonStyle(.plain).foregroundStyle(rose)
    }
    Button{form.insert(at:form.fields.chapters.count)}label:{Label("Új fejezet",systemImage:"plus")}
     .buttonStyle(.plain).foregroundStyle(rose).font(.body.weight(.medium))
   }
   ScrollViewReader{proxy in
    ScrollView{
     VStack(spacing:4){
      if form.fields.chapters.isEmpty{
       Text("Az első fejezet 00:00-kor indul. Adj meg legalább három fejezetet.").foregroundStyle(.secondary)
        .frame(maxWidth:.infinity,alignment:.leading).padding(10)
      }
      ForEach($form.fields.chapters){row in chapterRow(row).id(row.wrappedValue.id)}
     }.frame(maxWidth:.infinity)
    }.onChange(of:form.scrollTo){_,value in if let value{proxy.scrollTo(value,anchor:.center)}}
   }
   Text("Perc és másodperc · legalább 10 másodperc fejezetenként")
    .font(.caption).foregroundStyle(.secondary)
  }.frame(maxWidth:.infinity,alignment:.topLeading)
 }
 private var bodyFields:some View {
  VStack(spacing:14){
   title
   HStack(alignment:.top,spacing:18){
    descriptionFields
    chapterFields
   }
  }
 }
 private var fullText:some View {
  VStack(alignment:.leading,spacing:8){
   HStack{
    Text("Az első sor a cím. Alatta a teljes leírás és a fejezetek szerkeszthetők.")
    Spacer()
    counter(form.parsed.title.unicodeScalars.count,100,"karakter")
   }
   textArea("Teljes YouTube-adatlap",$form.buffer)
   SignatureInsert(signature:signature,text:$form.buffer)
   if !form.parsed.structured {
    Text("A külön mezőkhöz tedd a fejezeteket egymás alá, egy blokkba.").foregroundStyle(rose)
   }
  }
 }
 private var footer:some View {
  VStack(spacing:10){
   HStack(spacing:10){
    if !form.problem.isEmpty{
     Label(form.problem,systemImage:"exclamationmark.triangle").foregroundStyle(rose).textSelection(.enabled)
    }else if let issue=form.issue{
     Label(issue,systemImage:"exclamationmark.circle").foregroundStyle(rose)
    }else{
     Label(form.changed ? "Mentés után újra ellenőrizd a csomagot.":"A mentés helyi másolatot készít. Az eredeti megmarad.",systemImage:"lock.shield")
      .foregroundStyle(.secondary)
    }
    Spacer(minLength:2)
    counter(form.parsed.bodyBytes,5000,"bájt")
   }.font(.callout).fixedSize(horizontal:false,vertical:true)
   HStack(spacing:12){
    Button{form.restore(form.request.snapshot.original)}label:{Label("Eredeti visszaállítása",systemImage:"arrow.counterclockwise")}
     .buttonStyle(.plain).foregroundStyle(rose).disabled(!form.canRestore)
     .help("Az eredeti szöveg kerül a mezőkbe. A módosítás csak mentéskor lép életbe.")
    Spacer()
    if form.saving{ProgressView().controlSize(.small)}
    Button(form.changed ? "Mégsem":"Bezárás",action:cancel).keyboardShortcut(.cancelAction)
    Button("Mentés"){form.save(completion:saved)}
     .buttonStyle(.borderedProminent).keyboardShortcut("s",modifiers:.command)
     .disabled(!form.changed || form.issue != nil)
   }.controlSize(.large)
  }
 }
 var body:some View {
  VStack(spacing:0){
   header.padding(.horizontal,20).frame(height:54).background(StudioPalette.paper)
   Divider()
   Group{if form.full{fullText}else{bodyFields}}
    .frame(maxWidth:.infinity,maxHeight:.infinity).padding(.horizontal,20).padding(.vertical,14)
   Divider()
   footer.padding(.horizontal,20).padding(.vertical,12).background(StudioPalette.paper)
  }.frame(width:944,height:604).background(StudioPalette.canvas).tint(rose)
   .disabled(form.saving).interactiveDismissDisabled(form.changed || form.saving)
   .confirmationDialog("Bezárod mentés nélkül?",isPresented:$form.discard,titleVisibility:.visible){
    Button("Bezárás mentés nélkül",role:.destructive,action:close)
    Button("Szerkesztés folytatása",role:.cancel){}
   }message:{Text("A mostani módosítások elvesznek. A korábban mentett szöveg megmarad.")}
 }
}

struct SignatureInsert: View {
 let signature: String
 @Binding var text: String
 var body: some View {
  if let result=StudioPreferences.appendingSignature(signature,to:text){
   Button("Sablon hozzáadása"){text=result}
    .buttonStyle(.borderless).font(.callout).help("A beállításokban mentett szöveget a meglévő szöveg után illeszti.")
  }
 }
}
