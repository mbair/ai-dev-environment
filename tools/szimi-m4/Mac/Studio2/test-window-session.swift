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
  print("Window session OK")
 }
}
