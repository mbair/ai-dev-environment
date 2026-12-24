import Foundation

// Accept slow reads, but never let an older completion replace newer state.
struct RefreshOrder {
 private var issued = 0
 private var applied = 0
 mutating func begin() -> Int { issued += 1; return issued }
 mutating func accept(_ ticket:Int) -> Bool {
  guard ticket > applied, ticket <= issued else { return false }
  applied = ticket
  return true
 }
}

struct DeviceSession: Identifiable {
 let id = UUID()
 let projectID:String
 func folder(in base:URL) -> URL {
  base.appendingPathComponent(projectID).appendingPathComponent("work/usb-"+id.uuidString)
 }
 func accepts(_ active:String?) -> Bool { active == projectID }
}
