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

enum ExportRecovery {
 static func available(kind:String,status:String,revision:Int?,active:Int?,fingerprint:String?) -> Bool {
  guard let revision, revision==active, let fingerprint, !fingerprint.isEmpty else{return false}
  return ["failed","interrupted"].contains(status) &&
   ["approved-export-trial","export-trial","brand-master-trial"].contains(kind)
 }
}
