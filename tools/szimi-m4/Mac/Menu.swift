import AppKit
import ServiceManagement
import Metal
let root=Bundle.main.bundleURL.deletingLastPathComponent()
let queue=root.appendingPathComponent("M4-sor")
final class Studio: NSObject, NSApplicationDelegate {
 let icon=NSStatusBar.system.statusItem(withLength:NSStatusItem.variableLength)
 let menu=NSMenu()
 var worker:Process?
 var status=NSMenuItem()
 var login=NSMenuItem()
 func entry(_ title:String,_ action:Selector)->NSMenuItem {
  let m=menu.addItem(withTitle:title,action:action,keyEquivalent:"");m.target=self;return m
 }
 func applicationDidFinishLaunching(_ note:Notification) {
  icon.button?.title="Szimi M4";icon.menu=menu
  status=menu.addItem(withTitle:"Indítás…",action:nil,keyEquivalent:"")
  menu.addItem(withTitle:MTLCreateSystemDefaultDevice()?.name ?? "Metal nem elérhető",action:nil,keyEquivalent:"")
  menu.addItem(.separator())
  for (label,id) in [("M4 teljesítménypróba","bench"),("720p munkamásolat","proxy"),("Magyar átírás a kijelölt főhangból","asr"),("Blokkfotók olvasása","ocr"),("Animációpróba","animation")]{
   entry(label,#selector(submit(_:))).representedObject=id
  }
  _=entry("Feladatok és eredmények",#selector(show))
  login=entry("Indulás bejelentkezéskor",#selector(toggle))
  _=entry("Háttérfolyamat indítása",#selector(start))
  _=entry("Kilépés a futó feladat után",#selector(stop))
  if SMAppService.mainApp.status == .notRegistered {try? SMAppService.mainApp.register()}
  refresh(); start()
  Timer.scheduledTimer(withTimeInterval:3,repeats:true){[weak self] _ in self?.refresh()}
 }
 func refresh(){
  login.state=SMAppService.mainApp.status == .enabled ? .on : .off
  if let s=try? String(contentsOf:queue.appendingPathComponent("allapot.txt"),encoding:.utf8){
   status.title=s;icon.button?.title=s.hasPrefix("Fut") ? "Szimi M4 ●" : "Szimi M4"
  }
  if let p=worker,!p.isRunning { status.title="Leállt • nézd meg a naplót";icon.button?.title="Szimi M4 !"}
 }
 func error(_ e:Error){NSAlert(error:e).runModal()}
 @objc func toggle(){
  do {
   if SMAppService.mainApp.status == .requiresApproval {SMAppService.openSystemSettingsLoginItems()}
   else if SMAppService.mainApp.status == .enabled {try SMAppService.mainApp.unregister()}
   else {try SMAppService.mainApp.register()}
  }catch{self.error(error)}
  refresh()
 }
 func launch(_ args:[String])->Process?{
  do{
   let p=Process();p.currentDirectoryURL=root
   p.executableURL=root.appendingPathComponent(".hang/bin/python")
   p.arguments=["-I","-u","Mac/m4.py"]+args
   let f=queue.appendingPathComponent("menu.log")
   if !FileManager.default.fileExists(atPath:f.path){try Data().write(to:f)}
   let log=try FileHandle(forWritingTo:f);log.seekToEndOfFile()
   p.standardOutput=log;p.standardError=log
   try p.run();return p
  }catch{self.error(error);return nil}
 }
 @objc func start(){if worker?.isRunning != true {worker=launch(["serve",String(ProcessInfo.processInfo.processIdentifier)])}}
 @objc func submit(_ sender:NSMenuItem){start();if let id=sender.representedObject as? String {_=launch(["submit",id])}}
 @objc func show(){NSWorkspace.shared.open(queue)}
 @objc func stop(){NSApp.terminate(nil)}
}
let app=NSApplication.shared
let delegate=Studio()
app.delegate=delegate
app.run()
