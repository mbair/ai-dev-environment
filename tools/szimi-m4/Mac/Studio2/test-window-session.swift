import Foundation
@main struct WindowTests {
 static func main() throws {
  var order=RefreshOrder()
  let a=order.begin(), b=order.begin()
  precondition(order.accept(b))
  precondition(!order.accept(a) && !order.accept(b))
  let c=order.begin(), d=order.begin()
  precondition(order.accept(c) && order.accept(d))
  let base=URL(fileURLWithPath:"/tmp"), session=DeviceSession(projectID:"A")
  let folder=session.folder(in:base)
  precondition(session.folder(in:base)==folder)
  precondition(DeviceSession(projectID:"A").folder(in:base) != folder)
  precondition(session.accepts("A") && !session.accepts("B") && !session.accepts(nil))
  precondition(ExportRecovery.supports(2))
  for old in [nil,0,1,3] as [Int?] {precondition(!ExportRecovery.supports(old))}
  for status in ["failed","interrupted","running","succeeded"] {
   for kind in ["brand-master-trial","approved-export-trial","export-trial","draft"] {
    let ok=ExportRecovery.available(kind:kind,status:status,revision:2,active:2,fingerprint:"abc")
    precondition(ok == (kind != "draft" && ["failed","interrupted"].contains(status)))
    precondition(!ExportRecovery.available(kind:kind,status:status,revision:2,active:3,fingerprint:"abc"))
    precondition(!ExportRecovery.available(kind:kind,status:status,revision:2,active:2,fingerprint:nil))
   }
  }
  for mask in 0..<32 {
   let open=DraftNavigation.shouldOpen(processing:mask&1 != 0,kind:mask&2 != 0 ? "draft":"receipt-scan",
    status:mask&4 != 0 ? "succeeded":"failed",changed:mask&8 != 0,ready:mask&16 != 0)
   precondition(open == (mask==31))
  }
  func refresh(_ versions:[Int],_ id:Int?,final:Bool=false,ready:Bool=false,
               stamp:[String]=["movie","srt","plan"]) -> ReviewRefresh {
   ReviewRefresh.action(selected:id,available:versions,showingFinal:final,validFinal:ready,
     previous:["movie","srt","plan"],latest:stamp)
  }
  precondition(refresh([6,5],5) == .stay)
  precondition(refresh([6,5],nil) == .openLatest)
  precondition(refresh([6,5],4) == .unavailable)
  precondition(refresh([],5,final:true) == .unavailable)
  precondition(refresh([],nil) == .stay)
  precondition(refresh([5],5,final:true) == .fallbackToPreview)
  precondition(refresh([5],5,final:true,ready:true) == .stay)
  for changed in [["new","srt","plan"],["movie","new","plan"],["movie","srt","new"]] {
   precondition(refresh([5],5,stamp:changed) == .reload)
  }
  let root=FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
  let aFolder=root.appendingPathComponent("A"),bFolder=root.appendingPathComponent("B")
  for folder in [aFolder,bFolder]{try FileManager.default.createDirectory(at:folder,withIntermediateDirectories:true)}
  let changed=DispatchSemaphore(value:0),ready=DispatchSemaphore(value:0)
  let monitor=StudioChangeMonitor {changed.signal()}
  func follow(_ folder:URL) {
   monitor.follow([folder,folder]) {ready.signal()}
   precondition(ready.wait(timeout:.now()+3) == .success)
  }
  func store(_ folder:URL,_ text:String)throws{
   try Data(text.utf8).write(to:folder.appendingPathComponent("state.json"),options:.atomic)
  }
  follow(aFolder)
  try store(aFolder,"one")
  precondition(changed.wait(timeout:.now()+3) == .success)
  try store(aFolder,"two")
  precondition(changed.wait(timeout:.now()+3) == .success)
  follow(bFolder)
  try store(aFolder,"ignored")
  precondition(changed.wait(timeout:.now()+0.4) == .timedOut)
  try store(bFolder,"current")
  precondition(changed.wait(timeout:.now()+3) == .success)
  withExtendedLifetime(monitor) {}
  print("Window session and atomic project changes OK")
 }
}
