import SwiftUI
import Combine

final class StudioAIModel: ObservableObject {
 @Published var task=""
 @Published var context=""
 @Published var answer=""
 @Published var choice=""
 @Published var feedback=""
 @Published var busy=false
 @Published var usage=""
 @Published var quota=""
 @Published var lastUsage=""
 @Published var backend=UserDefaults.standard.string(forKey:"studio.ai.backend") ?? (fm.fileExists(atPath:root.appendingPathComponent(".local/ai-direct-private/profile.json").path) ? "direct":"codex") {
  didSet{UserDefaults.standard.set(backend,forKey:"studio.ai.backend")}
 }
 func run(_ action:String, strategy:String){
  guard !busy else{return}
  let data:[String:String]=["action":action,"strategy":strategy,"task":task,"context":context,"backend":backend]
  guard let payload=try? JSONSerialization.data(withJSONObject:data) else{return}
  busy=true;feedback=action=="run" ? "Feldolgozás a ChatGPT-keretből…":"Ellenőrzés…"
  if action=="run" || action=="benchmark"{answer=""}
  if action=="direct_connect"{feedback="Engedélyezd a hozzáférést a böngészőben."}
  DispatchQueue.global(qos:.userInitiated).async{ [self] in
   let p=Process(), input=Pipe(), output=Pipe()
   p.executableURL=root.appendingPathComponent(".local/tools/venv/bin/python")
   p.arguments=["-I",root.appendingPathComponent("Mac/ai_router.py").path]
   p.currentDirectoryURL=root;p.standardInput=input;p.standardOutput=output;p.standardError=FileHandle.nullDevice
   do{
    try p.run();try input.fileHandleForWriting.write(contentsOf:payload);try input.fileHandleForWriting.close()
    let raw=output.fileHandleForReading.readDataToEndOfFile();p.waitUntilExit()
    let result=(try? JSONSerialization.jsonObject(with:raw)) as? [String:String] ?? [:]
    DispatchQueue.main.async{ [self] in
     busy=false
     if let value=result["usage"]{usage=value}
     if let value=result["quota"]{quota=value}
     if let value=result["lastUsage"]{lastUsage=value}
     if let model=result["model"],let effort=result["effort"]{choice=model+" · "+effort}
     if let error=result["error"]{feedback=error}
     else if action=="benchmark",let text=result["result"]{backend="direct";answer=text;feedback="Az azonos próbakérések mérése elkészült."}
     else if action=="direct_connect"{backend="direct";feedback=result["result"] ?? "Nincs válasz."}
     else if action=="direct_status"{feedback=result["result"] ?? "Nincs válasz."}
     else if action=="run",let text=result["result"]{answer=text;feedback="Elkészült az ellenőrizendő javaslat."}
     else if action=="usage"{feedback="Használati adatok frissítve."}
     else if action=="status"{feedback=result["result"] ?? "Nincs válasz."}
     else {feedback=result["model"] == nil ? "Nincs válasz.":"Modell kiválasztva, tokenhasználat nélkül."}
    }
   }catch{DispatchQueue.main.async{ [self] in busy=false;feedback="Nem indítható a helyi Codex modul."}}
  }
 }
}
struct StudioAIPanel: View {
 let subtitle:URL
 let version:Int?
 @StateObject private var m=StudioAIModel()
 @AppStorage("studio.ai.strategy") private var strategy="auto"
 var body:some View {
  VStack(alignment:.leading,spacing:12){
   Label("Kizárólag ChatGPT-előfizetés",systemImage:"lock.shield").font(.headline).foregroundStyle(Color.green)
   Text("Nincs API-kulcs vagy fizetős API-tartalék. A kiválasztás helyben történik. A képfeldolgozás, OCR, átirat és render továbbra is helyi feladat.").foregroundStyle(.secondary)
   Picker("Modellválasztás",selection:$strategy){Text("Takarékos").tag("eco");Text("Automatikus").tag("auto");Text("Minőség").tag("quality")}.pickerStyle(.segmented)
   Button("ChatGPT-kapcsolat ellenőrzése"){m.run("status",strategy:strategy)}
   Picker("Kapcsolat",selection:$m.backend){ Text("Codex agent").tag("codex");Text("Közvetlen AI").tag("direct") }.pickerStyle(.segmented).onChange(of:m.backend){_,_ in if !m.busy{m.usage="";m.lastUsage="";m.run("usage",strategy:strategy)}}
   HStack{Button("Continue with ChatGPT"){m.run("direct_connect",strategy:strategy)};Button("Közvetlen állapot"){m.run("direct_status",strategy:strategy)};Button("Három modell mérése"){m.run("benchmark",strategy:strategy)}}
   Text("A közvetlen kapcsolat OAuth-jóváhagyást igényel. A mérés azonos rövid kérést küld mindhárom modellnek. Nincs fizetős tartalék.").font(.caption).foregroundStyle(.secondary)
   Divider()
   Text("Tokenhasználat és előfizetési keret · "+(m.backend=="direct" ? "Közvetlen AI":"Codex")).font(.headline)
   Button("Használat frissítése"){m.run("usage",strategy:strategy)}
   if !m.quota.isEmpty{Text(m.quota).font(.callout).textSelection(.enabled)}
   if !m.usage.isEmpty{Text(m.usage).font(.system(.caption,design:.monospaced)).textSelection(.enabled)}
   if !m.lastUsage.isEmpty{Label("Utolsó kérés",systemImage:"chart.bar").font(.headline);Text(m.lastUsage).font(.callout).textSelection(.enabled)}
   Text("A Studio tokenösszesítése a mérés bevezetésétől számol. A gyorsítótárazott és reasoning tokenek részhalmazok. A keret közös fiókszintű; közben más ChatGPT-használat is változtathatja.").font(.caption).foregroundStyle(.secondary)
   Divider()
   Text("Feladat").font(.headline)
   TextField("Pl. Javítsd a felirat helyesírását.",text:$m.task).textFieldStyle(.roundedBorder)
   Text("Forrás (opcionális) • csak a megadott szöveg kerül elküldésre").font(.caption)
   TextEditor(text:$m.context).frame(minHeight:120).padding(5).background(.white)
   HStack{
    Button("v\(version ?? 0) felirat beolvasása"){m.context=read(subtitle)}.disabled(version==nil || !exists(subtitle))
    Button("Modell előnézete"){m.run("route",strategy:strategy)}.disabled(m.task.isEmpty)
    Spacer()
    Button("AI-javaslat készítése"){m.run("run",strategy:strategy)}.buttonStyle(.borderedProminent).disabled(m.task.isEmpty)
   }
   if !m.choice.isEmpty{Label(m.choice,systemImage:"cpu").font(.headline)}
   if m.busy{ProgressView().controlSize(.small)}
   Text(m.feedback).textSelection(.enabled)
   if !m.answer.isEmpty{
    Divider();Text("Javaslat • ellenőrizd mentés előtt").font(.headline)
    Text(m.answer).textSelection(.enabled).frame(maxWidth:.infinity,alignment:.leading)
    Button("Javaslat másolása"){NSPasteboard.general.clearContents();NSPasteboard.general.setString(m.answer,forType:.string)}
   }
  }.disabled(m.busy)
 }
}
