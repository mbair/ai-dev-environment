import SwiftUI
import AppKit
import ImageIO

struct ReceiptScanLink:Decodable,Equatable {let path:String;let sha256:String;let assets:[String]?}
struct PrintedSuggestion:Decodable,Equatable {let name:String;let printedTotal:String;let quantity:String;let unit:String}
struct ReceiptLine:Decodable,Identifiable,Equatable {let suggestion:PrintedSuggestion?;let suggestedStore:String?;let sourceKind:String?;let index:Int;let text:String;let confidence:Double;let y:Double;var id:Int{index}}
struct ReceiptReport:Decodable,Identifiable,Equatable {let asset:String;let lines:[ReceiptLine];var id:String{asset}}
struct ReceiptRow:Decodable,Identifiable,Equatable {let id:String;let name:String;let store:String;let paid:String;let quantity:String;let unit:String;let kind:String;let verified:Bool}

final class ReceiptForm:ObservableObject {
 @Published var document:String=""
 @Published var line:ReceiptLine?
 @Published var name=""
 @Published var store=""
 @Published var paid=""
 @Published var quantity="1"
 @Published var unit="db"
 @Published var kind="product"
 @Published var confirmed=false
 @Published var separatePurchase=false
 @Published var image:NSImage?
 @Published var zoom:NSImage?
 var originalCG:CGImage?
}

struct ReceiptReviewView:View {
 let projectDir:URL
 let assets:[Asset]
 let report:[ReceiptReport]
 let verified:[ReceiptRow]
 let onSave:(String,Int,String,String,String,String,String,String,Bool)->Void
 let onClose:()->Void
 @StateObject private var form=ReceiptForm()
 var body:some View {
  VStack(alignment:.leading,spacing:16){
   Text("Blokkárak ellenőrzése").font(.title2.bold())
   Text("A beolvasott szöveg csak javaslat. A fotó alapján add meg a ténylegesen fizetett összeget, az alkalmazott akcióval együtt.").foregroundStyle(.secondary)
   if report.isEmpty{Text("Nincs olvasható blokk. Adj hozzá egy másik fotót.").foregroundStyle(.secondary)}
   else{
    Picker("Blokkfotó",selection:$form.document){ForEach(report){r in Text((assets.first{$0.id==r.asset}?.name ?? "Blokkfotó") + (r.lines.isEmpty ? " · olvasatlan" : "")).tag(r.asset)}}
    HStack(alignment:.top,spacing:16){
     VStack(alignment:.leading,spacing:8){
      if let image=form.image{Image(nsImage:image).resizable().scaledToFit().frame(maxHeight:340).frame(maxWidth:.infinity).background(.black.opacity(0.06),in:RoundedRectangle(cornerRadius:8))}
      else{Label("A fotó előnézete nem érhető el.",systemImage:"photo")}
      if let zoom=form.zoom{Image(nsImage:zoom).resizable().scaledToFit().frame(maxHeight:150).overlay(RoundedRectangle(cornerRadius:5).stroke(.orange.opacity(0.7),lineWidth:1));Text("A kiválasztott sor nagyítása").font(.caption).foregroundStyle(.secondary)}
     Text("A bizonylat eredeti képe").font(.caption).foregroundStyle(.secondary)
     }.frame(width:280)
     VStack(alignment:.leading,spacing:8){
      Text("Felismert sorok").font(.headline)
      if report.first(where:{$0.asset==form.document})?.lines.isEmpty == true {
       Text("A fotón nem sikerült szöveget felismerni. Bezárás után válaszd a Kimaradt képek beolvasása gombot.").foregroundStyle(.secondary)
      }
      ScrollView{LazyVStack(alignment:.leading,spacing:5){ForEach(report.first{$0.asset==form.document}?.lines ?? []){r in
       Button{choose(r)}label:{HStack{Text(r.text).frame(maxWidth:.infinity,alignment:.leading);if r.confidence<0.7{Image(systemName:"exclamationmark.triangle").foregroundStyle(.orange)}}.padding(9).background(form.line?.id==r.id ? Color.accentColor.opacity(0.2):Color.secondary.opacity(0.05),in:RoundedRectangle(cornerRadius:7))}.buttonStyle(.plain)
      }}}.frame(height:230)
      if let line=form.line{Text(line.text).font(.callout.weight(.medium));if line.suggestion != nil{Text("A blokk nyomtatott összege előtöltve. Akciónál javítsd a ténylegesen fizetett összegre.").font(.caption).foregroundStyle(.orange)};TextField("Termék vagy tétel neve",text:$form.name);TextField("Üzlet neve",text:$form.store);HStack{TextField("Fizetett összeg (Ft)",text:$form.paid);TextField("Mennyiség",text:$form.quantity).frame(width:90);TextField("Egység",text:$form.unit).frame(width:70)}
       Picker("Típus",selection:$form.kind){Text("Termék").tag("product");Text("Kupon").tag("coupon");Text("Betétdíj").tag("deposit");Text("Visszaváltás").tag("return");Text("Egyéb").tag("other")}
       if line.sourceKind=="dmAppScreenshot"{
        Label("A dm alkalmazás listázott ára nem feltétlenül a fizetett összeg. Kupont ne számolj automatikusan a termékhez.",systemImage:"exclamationmark.triangle").font(.caption).foregroundStyle(.orange)
       }
       Toggle(line.sourceKind=="dmAppScreenshot" ? "A ténylegesen fizetett árat és az egységet is ellenőriztem." : "A fotón ellenőriztem a fizetett összeget és az egységet.",isOn:$form.confirmed)
       if verified.contains(where:{$0.name.caseInsensitiveCompare(form.name) == .orderedSame && $0.store.caseInsensitiveCompare(form.store) == .orderedSame}){Toggle("Ha azonos tétel, ez biztosan külön vásárlás.",isOn:$form.separatePurchase).font(.caption)}
      }
     }.textFieldStyle(.roundedBorder)
    }
   }
   if !verified.isEmpty {Text("Már ellenőrzött tételek: \(verified.count)").font(.callout)}
   HStack{Button("Bezárás",action:onClose);Spacer();Button("Tétel mentése"){if let line=form.line{onSave(form.document,line.index,form.name,form.store,form.paid,form.quantity,form.unit,form.kind,form.separatePurchase)}}.buttonStyle(.borderedProminent).disabled(form.line==nil || !form.confirmed || form.name.trimmingCharacters(in:.whitespaces).isEmpty || form.store.trimmingCharacters(in:.whitespaces).isEmpty || form.paid.isEmpty || form.quantity.isEmpty || form.unit.isEmpty)}
  }.padding(24).frame(width:830).background(StudioPalette.canvas).onAppear{form.document=report.first(where:{!$0.lines.isEmpty})?.asset ?? "";loadImage()}.onChange(of:form.document){_,_ in form.line=nil;form.confirmed=false;form.separatePurchase=false;form.name="";form.paid="";loadImage()}
 }
 private func choose(_ r:ReceiptLine){
  form.line=r;form.name=r.suggestion?.name ?? "";form.paid=r.suggestion?.printedTotal ?? "";form.quantity=r.suggestion?.quantity ?? "1";form.unit=r.suggestion?.unit ?? "db";form.store=r.suggestedStore ?? "";form.kind="product";form.confirmed=false;form.separatePurchase=false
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
