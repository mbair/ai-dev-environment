import Foundation
@main struct WindowTests {
 static func main() {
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
  print("Window session OK")
 }
}
