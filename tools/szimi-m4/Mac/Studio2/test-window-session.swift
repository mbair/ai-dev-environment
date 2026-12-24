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
  print("Window session OK")
 }
}
