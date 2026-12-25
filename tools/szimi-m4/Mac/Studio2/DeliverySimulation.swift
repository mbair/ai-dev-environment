import SwiftUI
import Combine

struct MockDeliveryState:Decodable,Equatable {let phase:String?;let video:String?;let captionDone:Bool?;let thumbnailDone:Bool?}
struct SimulationBinding:Decodable,Equatable,Hashable {
 let project:String;let revision:Int;let inputHash:String?;let packageID:String?;let brandKey:String?;let masterVideoHash:String?;let masterSubtitleHash:String?;let reviewVideoHash:String?
}
struct MockDelivery:Decodable,Equatable {let binding:SimulationBinding?;let revision:Int;let simulationOnly:Bool;let state:MockDeliveryState;let archived:Bool?;let declarations:[String:Bool];let calls:[String]}
final class MockDeliveryForm:ObservableObject{
 @Published var kids=""
 @Published var paid=""
 @Published var synthetic=""
 @Published var rights=false
 @Published var quality=false
 @Published var rightsFinal=false
 @Published var monetization=false
 @Published var suitable=false
}
struct DeliverySimulation:View{
 let record:MockDelivery?
 let stale:Bool
 let busy:Bool
 let run:(String,[String])->Void
 @StateObject private var form=MockDeliveryForm()
 private var phase:String{record?.state.phase ?? ""}
 private var privateReady:Bool{phase=="private" && record?.state.thumbnailDone==true && record?.state.captionDone==true}
 private var questionsComplete:Bool{[form.kids,form.paid,form.synthetic].allSatisfy{!$0.isEmpty} && form.rights}
 private var finalReady:Bool{form.quality && form.rightsFinal && form.monetization && form.suitable}
 var body:some View{
  Card{VStack(alignment:.leading,spacing:14){
   Label("Közzétételi gyakorló mód",systemImage:"checklist").font(.title3.bold())
   Text("Ez teljesen helyi próba. Tesztcsatornát és fiktív videóazonosítót használunk; sem videó, sem adat nem kerül a YouTube-ra.").foregroundStyle(.secondary)
   if stale{
    Label("A korábbi próba már nem az aktuális csomaghoz tartozik.",systemImage:"exclamationmark.triangle").font(.headline).foregroundStyle(.orange)
    Text("A videó vagy az adatlap megváltozott. A régi eredmény megmarad, de nem használható fel új jóváhagyásként.").foregroundStyle(.secondary)
   }else if phase=="public"{
    Label("A szimuláció sikeresen befejeződött",systemImage:"checkmark.circle.fill").font(.headline).foregroundStyle(.green)
    Text("Valódi videó nem lett nyilvános. A helyi eredmények megmaradtak.").foregroundStyle(.secondary)
   }else if privateReady{
    Label("Szimulált privát csomag kész",systemImage:"lock.fill").font(.headline)
    Status(title:"Tesztvideó",good:true);Status(title:"Tesztindexkép",good:true);Status(title:"Teszt magyar felirat",good:true)
    Divider()
    Text("Közzététel előtti ellenőrzés próbája").font(.headline)
    Toggle("A 4K videó minőségét ellenőriztem (próba)",isOn:$form.quality)
    Toggle("A jogokat ellenőriztem (próba)",isOn:$form.rightsFinal)
    Toggle("A bevételszerzést ellenőriztem (próba)",isOn:$form.monetization)
    Toggle("A hirdetőbarát minősítést ellenőriztem (próba)",isOn:$form.suitable)
    Button("Szimuláció · Most nyilvánossá teszem"){run("public",["yes","yes","yes","yes"])}.buttonStyle(.borderedProminent).disabled(busy || !finalReady)
   }else if ["creating","caption-creating","publishing"].contains(phase){
    Label("A szimulált művelet eredménye ellenőrzést igényel.",systemImage:"exclamationmark.triangle").foregroundStyle(.orange)
    Button("A helyi tesztállapot egyeztetése"){run("reconcile",[])}.disabled(busy)
   }else{
    Text("Próbanyilatkozatok").font(.headline)
    question("Gyerekeknek készült?",value:$form.kids)
    question("Fizetett promóciót tartalmaz?",value:$form.paid)
    question("Valósághű mesterséges tartalmat tartalmaz?",value:$form.synthetic)
    Toggle("A tesztcsomag jogait ellenőriztem.",isOn:$form.rights)
    Button("Szimuláció · Mentés privátként"){run("private",[form.kids,form.paid,form.synthetic,form.rights ? "yes":"no"])}.buttonStyle(.borderedProminent).disabled(busy || !questionsComplete)
   }
   if let record{
    Divider()
    Text("Helyi tesztműveletek: "+String(record.calls.count)).font(.caption).foregroundStyle(.secondary)
    Button("Új szimuláció · a korábbi megmarad"){run("reset",[])}.disabled(busy)
   }
  }}.onAppear{
   if let record,!stale{
    func choice(_ name:String)->String{record.declarations[name].map{$0 ? "yes":"no"} ?? ""}
    form.kids=choice("kids");form.paid=choice("paid");form.synthetic=choice("synthetic");form.rights=true
   }
  }.onChange(of:record){_,new in if new==nil{form.kids="";form.paid="";form.synthetic="";form.rights=false;form.quality=false;form.rightsFinal=false;form.monetization=false;form.suitable=false}}
 }
 private func question(_ label:String,value:Binding<String>)->some View{
  Picker(label,selection:value){Text("Nincs megadva").tag("");Text("Igen").tag("yes");Text("Nem").tag("no")}.pickerStyle(.segmented)
 }
}
