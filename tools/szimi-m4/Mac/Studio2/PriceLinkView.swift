import SwiftUI
import Foundation

struct PriceCandidate:Decodable,Identifiable,Equatable {let rowID:String;let rowHash:String;let name:String;let store:String;let paid:String;let quantity:String;let unit:String;let score:Double;var id:String{rowID}}
struct PriceSuggestion:Decodable,Identifiable,Equatable {let id:String;let revision:Int;let startMs:Int;let endMs:Int;let caption:String;let storeHint:String?;let matches:[PriceCandidate];let preferred:String?}
struct PriceSuggestions:Decodable,Equatable {let revision:Int;let key:String;let items:[PriceSuggestion];let stale:Bool}
struct PriceEvent:Decodable,Identifiable,Equatable {let id:String;let revision:Int;let rowID:String;let name:String;let store:String;let startMs:Int;let endMs:Int;let unitPrice:String;let unit:String;let verified:Bool}
final class PriceLinkForm:ObservableObject {
 @Published var row="" {didSet{if oldValue != row{confirmed=false}}}
 @Published var from="" {didSet{if oldValue != from{confirmed=false}}}
 @Published var until="" {didSet{if oldValue != until{confirmed=false}}}
 @Published var confirmed=false
}
struct PriceLinkView:View {
 let rows:[ReceiptRow];let duration:Double;let position:Double;let caption:String
 var suggestion:PriceSuggestion?=nil
 let saving:Bool
 let message:String
 let save:(String,Int,Int)->Void;let close:()->Void
 @StateObject private var form=PriceLinkForm()
 private var sorted:[ReceiptRow]{
  let tokens=Set(caption.lowercased().components(separatedBy:.alphanumerics.inverted).filter{$0.count>=3})
  let suggested=Set(suggestion?.matches.map(\.rowID) ?? [])
  return rows.sorted{a,b in
   if suggested.contains(a.id) != suggested.contains(b.id){return suggested.contains(a.id)}
   func score(_ r:ReceiptRow)->Int{Set(r.name.lowercased().components(separatedBy:.alphanumerics.inverted).filter{$0.count>=3}).intersection(tokens).count}
   return score(a)>score(b)
  }
 }
 private var start:Int?{Double(form.from.replacingOccurrences(of:",",with:".")).flatMap{$0.isFinite && $0>=0 && $0<=duration ? Int(($0*1000).rounded()):nil}}
 private var end:Int?{Double(form.until.replacingOccurrences(of:",",with:".")).flatMap{$0.isFinite && $0>=0 && $0<=duration ? Int(($0*1000).rounded()):nil}}
 private var valid:Bool {if let a=start,let b=end{return b-a>=5000 && form.confirmed && rows.contains{$0.id==form.row && $0.verified && $0.kind=="product"}};return false}
 var body:some View {
  VStack(alignment:.leading,spacing:15){
   Text("Ár hozzákapcsolása a jelenethez").font(.title2.bold())
   if saving {ProgressView("Ár mentése…").controlSize(.small)}
   else if !message.isEmpty {Text(message).font(.callout).foregroundStyle(.red).textSelection(.enabled)}
   Text("Csak az ellenőrzött blokktermékek választhatók. Nézd meg, valóban ezt mutatja-e Szimi ebben a részben.").foregroundStyle(.secondary)
   if !caption.isEmpty{Text(caption).font(.callout).padding(10).frame(maxWidth:.infinity,alignment:.leading).background(.secondary.opacity(0.08),in:RoundedRectangle(cornerRadius:8))}
   Picker("Ellenőrzött tétel",selection:$form.row){Text("Válassz terméket").tag("");ForEach(sorted){r in Text(r.name+" · "+r.store+" · "+r.paid+" Ft / "+r.quantity+" "+r.unit).tag(r.id)}}
   HStack{TextField("Kezdet, mp",text:$form.from);TextField("Vége, mp",text:$form.until)}.textFieldStyle(.roundedBorder)
   Text("Legalább 5 mp, a videó időtartamán belül.").font(.caption).foregroundStyle(.secondary)
   Toggle("A jelenetben ezt a terméket mutatja, és az ellenőrzött ár ehhez tartozik.",isOn:$form.confirmed)
   HStack{Button("Mégsem",action:close);Spacer();Button("Árkapcsolat mentése"){if let a=start,let b=end{save(form.row,a,b)}}.buttonStyle(.borderedProminent).disabled(!valid)}
   Text("A tervben mentjük; a végleges arculati render jóváhagyása külön történik.").font(.caption).foregroundStyle(.secondary)
  }.disabled(saving).interactiveDismissDisabled(saving).padding(24).frame(width:610).background(StudioPalette.canvas).onAppear{
   if let suggestion{
    form.row=suggestion.preferred ?? ""
    form.from=String(format:"%.3f",Double(suggestion.startMs)/1000);form.until=String(format:"%.3f",Double(suggestion.endMs)/1000)
   }else{
    let a=min(max(0,position),max(0,duration-5))
    form.from=String(format:"%.2f",a);form.until=String(format:"%.2f",min(duration,a+6))
   }
  }
 }
}
