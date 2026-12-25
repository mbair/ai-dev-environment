import SwiftUI
import AppKit
import ImageIO

struct ReceiptScanLink:Decodable,Equatable {let path:String;let sha256:String;let assets:[String]?}
struct PrintedSuggestion:Decodable,Equatable {let name:String;let printedTotal:String;let quantity:String;let unit:String}
struct ReceiptLine:Decodable,Identifiable,Equatable {let suggestion:PrintedSuggestion?;let suggestedStore:String?;let sourceKind:String?;let index:Int;let text:String;let confidence:Double;let y:Double;var id:Int{index}}
struct ReceiptReport:Decodable,Identifiable,Equatable {let asset:String;let lines:[ReceiptLine];var id:String{asset}}
struct ReceiptEvidence: Decodable, Equatable {
 let asset,raw:String
 let y:Double
 let index:Int
 enum CodingKeys: CodingKey {case asset,index,y,raw}
 init(from decoder:Decoder)throws{
  let c=try? decoder.container(keyedBy:CodingKeys.self)
  asset=(try? c?.decode(String.self,forKey:.asset)) ?? ""
  raw=(try? c?.decode(String.self,forKey:.raw)) ?? ""
  y=(try? c?.decode(Double.self,forKey:.y)) ?? -1
  index=(try? c?.decode(Int.self,forKey:.index)) ?? -1
 }
 func matches(_ document:String,_ line:ReceiptLine)->Bool {
  guard asset==document,index>=0,(0...1).contains(y),(0...1).contains(line.y) else{return false}
  return abs((y*100000).rounded(.toNearestOrEven)-(line.y*100000).rounded(.toNearestOrEven))<10 && raw==line.text.split(whereSeparator:{$0.isWhitespace}).joined(separator:" ")
 }
}
struct ReceiptRow:Decodable,Identifiable,Equatable {let id:String;let name:String;let store:String;let paid:String;let quantity:String;let unit:String;let kind:String;let verified:Bool;var evidence:ReceiptEvidence?=nil}

final class ReceiptForm:ObservableObject {
 @Published var document:String=""
 @Published var line:ReceiptLine?
 @Published var name="" {didSet{if oldValue != name {confirmed=false;separatePurchase=false}}}
 @Published var store="" {didSet{if oldValue != store {confirmed=false;separatePurchase=false}}}
 @Published var paid="" {didSet{if oldValue != paid {confirmed=false;separatePurchase=false}}}
 @Published var quantity="1" {didSet{if oldValue != quantity {confirmed=false;separatePurchase=false}}}
 @Published var unit="db" {didSet{if oldValue != unit {confirmed=false;separatePurchase=false}}}
 @Published var kind="product" {didSet{if oldValue != kind {confirmed=false;separatePurchase=false}}}
 @Published var confirmed=false
 @Published var separatePurchase=false
 @Published var image:NSImage?
 @Published var zoom:NSImage?
 @Published var submitted=false
 @Published var saved=false
 @Published var showSuggestions=false
 var originalCG:CGImage?
 func reset(saved:Bool=false){
  self.saved=saved;submitted=false;line=nil;zoom=nil
  name="";store="";paid="";quantity="1";unit="db";kind="product"
  confirmed=false;separatePurchase=false
 }
}

struct ReceiptReviewView:View {
 let projectDir:URL
 let assets:[Asset]
 let report:[ReceiptReport]
 let verified:[ReceiptRow]
 let saving:Bool
 let message:String
 let savedToken:UUID
 let onSave:(String,Int,String,String,String,String,String,String,Bool)->Void
 let onClose:()->Void
 @StateObject private var form=ReceiptForm()
 private var photoLines:[ReceiptLine] {report.first{$0.asset==form.document}?.lines ?? []}
 private var candidates:[ReceiptLine] {photoLines.filter{$0.suggestion != nil}}
 private var visibleLines:[ReceiptLine] {form.showSuggestions && !candidates.isEmpty ? candidates : photoLines}
 private func record(_ r:ReceiptLine)->ReceiptRow? {
  verified.first{$0.verified && $0.evidence?.matches(form.document,r)==true}
 }
 var body:some View {
  VStack(alignment:.leading,spacing:10){
   Text("Blokkárak ellenőrzése").font(.title2.bold())
   Text("A beolvasott szöveg csak javaslat. A fotó alapján add meg a ténylegesen fizetett összeget, az alkalmazott akcióval együtt.").foregroundStyle(.secondary)
   if report.isEmpty{Text("Nincs olvasható blokk. Adj hozzá egy másik fotót.").foregroundStyle(.secondary)}
   else{
    Picker("Blokkfotó",selection:$form.document){ForEach(report){r in Text((assets.first{$0.id==r.asset}?.name ?? "Blokkfotó") + (r.lines.isEmpty ? " · olvasatlan" : "")).tag(r.asset)}}
    HStack(alignment:.top,spacing:10){
     VStack(alignment:.leading,spacing:8){
      if let image=form.image{Image(nsImage:image).resizable().scaledToFit().frame(maxHeight:295).frame(maxWidth:.infinity).background(.black.opacity(0.06),in:RoundedRectangle(cornerRadius:8))}
      else{Label("A fotó előnézete nem érhető el.",systemImage:"photo")}
      if let zoom=form.zoom{Image(nsImage:zoom).resizable().scaledToFit().frame(maxHeight:100).overlay(RoundedRectangle(cornerRadius:5).stroke(.orange.opacity(0.7),lineWidth:1));Text("A kiválasztott sor nagyítása").font(.caption).foregroundStyle(.secondary)}
     Text("A bizonylat eredeti képe").font(.caption).foregroundStyle(.secondary)
     }.frame(width:280)
     VStack(alignment:.leading,spacing:8){
      HStack{
       Text("Felismert sorok").font(.headline)
       Spacer()
       if !candidates.isEmpty {
        Picker("Szűrés",selection:$form.showSuggestions){
         Text("Mind · \(photoLines.count)").tag(false)
         Text("Termékjavaslat · \(candidates.count)").tag(true)
        }.labelsHidden().pickerStyle(.segmented).fixedSize()
       }
      }
      if report.first(where:{$0.asset==form.document})?.lines.isEmpty == true {
       Text("A fotón nem sikerült szöveget felismerni. Bezárás után válaszd a Kimaradt képek beolvasása gombot.").foregroundStyle(.secondary)
      }
      ScrollView{LazyVStack(alignment:.leading,spacing:5){ForEach(visibleLines){r in
       Button{choose(r)}label:{HStack{Text(r.text).frame(maxWidth:.infinity,alignment:.leading);if let item=record(r){Label(item.paid+" Ft",systemImage:"checkmark.circle.fill").foregroundStyle(StudioPalette.rose)}else if r.confidence<0.7{Image(systemName:"exclamationmark.triangle").foregroundStyle(.orange)}}.padding(9).background(form.line?.id==r.id ? Color.accentColor.opacity(0.2):Color.secondary.opacity(0.05),in:RoundedRectangle(cornerRadius:7))}.buttonStyle(.plain)
      }}}.frame(height:154)
      if let line=form.line{Text(line.text).font(.callout.weight(.medium));if record(line) != nil{Text("Mentett tétel javítása").font(.caption.bold())}else if line.suggestion != nil{Text("A blokk nyomtatott összege előtöltve. Akciónál javítsd a ténylegesen fizetett összegre.").font(.caption).foregroundStyle(.orange)};TextField("Termék vagy tétel neve",text:$form.name);TextField("Üzlet neve",text:$form.store);HStack{TextField("Fizetett összeg (Ft)",text:$form.paid);TextField("Mennyiség",text:$form.quantity).frame(width:90);TextField("Egység",text:$form.unit).frame(width:70)}
       Picker("Típus",selection:$form.kind){Text("Termék").tag("product");Text("Kupon").tag("coupon");Text("Betétdíj").tag("deposit");Text("Visszaváltás").tag("return");Text("Egyéb").tag("other")}
       if line.sourceKind=="dmAppScreenshot"{
        Label("A dm alkalmazás listázott ára nem feltétlenül a fizetett összeg. Kupont ne számolj automatikusan a termékhez.",systemImage:"exclamationmark.triangle").font(.caption).foregroundStyle(.orange)
       }
       Toggle(line.sourceKind=="dmAppScreenshot" ? "A ténylegesen fizetett árat és az egységet is ellenőriztem." : "A fotón ellenőriztem a fizetett összeget és az egységet.",isOn:$form.confirmed)
       if verified.contains(where:{$0.evidence?.asset != form.document && $0.name.caseInsensitiveCompare(form.name) == .orderedSame && $0.store.caseInsensitiveCompare(form.store) == .orderedSame}){Toggle("Ha azonos tétel, ez biztosan külön vásárlás.",isOn:$form.separatePurchase).font(.caption)}
      }
     }.textFieldStyle(.roundedBorder)
    }
   }
   HStack{
    Button("Bezárás",action:onClose)
    if saving{ProgressView().controlSize(.small);Text("Mentés…")}
    else if form.submitted && !message.isEmpty{Text(message).foregroundStyle(.red).lineLimit(2).help(message)}
    else if form.saved{Label("Tétel mentve. Választhatsz újabb sort.",systemImage:"checkmark.circle.fill")}
    else{Text("\(verified.filter(\.verified).count) ellenőrzött tétel").foregroundStyle(.secondary)}
    Spacer()
    Button("Tétel mentése"){
     guard canSave,let line=form.line else{return}
     form.submitted=true
     onSave(form.document,line.index,form.name,form.store,form.paid,form.quantity,form.unit,form.kind,form.separatePurchase)
    }.buttonStyle(.borderedProminent).disabled(!canSave)
   }
  }.padding(18).frame(width:830).background(StudioPalette.canvas).disabled(saving).interactiveDismissDisabled(saving)
   .onAppear{form.document=report.first(where:{!$0.lines.isEmpty})?.asset ?? report.first?.asset ?? "";loadImage()}
   .onChange(of:form.document){_,_ in form.reset();form.showSuggestions=false;loadImage()}
   .onChange(of:savedToken){_,_ in if form.submitted{form.reset(saved:true)}}
 }
 private var canSave:Bool {
  guard !saving,let line=form.line,report.first(where:{$0.asset==form.document})?.lines.contains(line)==true,form.image != nil,form.confirmed else{return false}
  return [form.name,form.store,form.paid,form.quantity,form.unit].allSatisfy{!$0.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty}
 }
 private func choose(_ r:ReceiptLine){
  guard !saving,form.line != r else{return}
  form.reset()
  form.line=r
  if let item=record(r){
   form.name=item.name;form.store=item.store;form.paid=item.paid;form.quantity=item.quantity;form.unit=item.unit;form.kind=item.kind
  }else{
   form.name=r.suggestion?.name ?? "";form.paid=r.suggestion?.printedTotal ?? "";form.quantity=(r.suggestion?.quantity ?? "1").replacingOccurrences(of:".",with:",");form.unit=r.suggestion?.unit ?? "db";form.store=r.suggestedStore ?? ""
   if form.store.isEmpty {
    let stores=Set(verified.filter{$0.verified && $0.evidence?.asset==form.document}.map(\.store))
    if stores.count==1 {form.store=stores.first ?? ""}
   }
  }
  if let image=form.originalCG{
   let h=CGFloat(image.height);let y=max(0,min(h-1,r.y*h));let a=max(0,y-h*0.035), b=min(h,y+h*0.035)
   if let crop=image.cropping(to:CGRect(x:0,y:a,width:CGFloat(image.width),height:b-a)){form.zoom=NSImage(cgImage:crop,size:.zero)}
  }
 }
 private func loadImage(){
  form.image=nil;form.zoom=nil;form.originalCG=nil
  guard let a=assets.first(where:{$0.id==form.document}),let source=CGImageSourceCreateWithURL(projectDir.appendingPathComponent(a.path) as CFURL,nil),
  let cg=CGImageSourceCreateThumbnailAtIndex(source,0,[kCGImageSourceCreateThumbnailFromImageAlways:true,kCGImageSourceCreateThumbnailWithTransform:true,kCGImageSourceThumbnailMaxPixelSize:1200] as CFDictionary)else{return}
  form.originalCG=cg;form.image=NSImage(cgImage:cg,size:.zero)
 }
}
