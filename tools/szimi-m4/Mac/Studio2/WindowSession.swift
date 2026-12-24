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
 // Keep in sync with the approved cut and encoder profile in export_trial.py.
 static func supports(_ schema:Int?) -> Bool {schema == 2}
 static func available(kind:String,status:String,revision:Int?,active:Int?,fingerprint:String?) -> Bool {
  guard let revision, revision==active, let fingerprint, !fingerprint.isEmpty else{return false}
  return ["failed","interrupted"].contains(status) &&
   ["approved-export-trial","export-trial","brand-master-trial"].contains(kind)
 }
}

enum DraftNavigation {
 static func shouldOpen(processing:Bool,kind:String?,status:String?,changed:Bool,ready:Bool) -> Bool {
  processing && kind=="draft" && status=="succeeded" && changed && ready
 }
}

// Observe parent directories so an atomic state.json replacement is visible.
// This class never writes, and never holds open the media or state files.
final class StudioChangeMonitor {
 private let queue = DispatchQueue(label:"hu.beautybyszimi.studio.changes",qos:.utility)
 private var sources:[String:DispatchSourceFileSystemObject]=[:]
 private var pending:DispatchWorkItem?
 private let changed: () -> Void
 init(changed:@escaping () -> Void) { self.changed=changed }
 func follow(_ directories:[URL],ready:(() -> Void)?=nil) {
  let paths=Set(directories.filter(\.isFileURL).map{$0.standardizedFileURL.path})
  queue.async { [weak self] in
   guard let self else{return}
   for path in Set(self.sources.keys).subtracting(paths) {
    self.sources.removeValue(forKey:path)?.cancel()
   }
   for path in paths where self.sources[path] == nil {
    let descriptor=open(path,O_EVTONLY | O_CLOEXEC | O_DIRECTORY | O_NOFOLLOW)
    guard descriptor>=0 else{continue}
    let source=DispatchSource.makeFileSystemObjectSource(fileDescriptor:descriptor,
       eventMask:[.write,.rename,.delete,.revoke],queue:self.queue)
    source.setCancelHandler{close(descriptor)}
    source.setEventHandler { [weak self] in
     guard let self,let current=self.sources[path],current.handle == descriptor else{return}
     if !current.data.intersection([.rename,.delete,.revoke]).isEmpty {
      self.sources.removeValue(forKey:path)?.cancel()
     }
     // Coalesce bursts, but don't wait indefinitely for an active worker to stop writing.
     guard self.pending==nil else{return}
     let work=DispatchWorkItem{[weak self] in
      guard let self else{return}
      self.pending=nil
      self.changed()
     }
     self.pending=work
     self.queue.asyncAfter(deadline:.now()+0.18,execute:work)
    }
    self.sources[path]=source
    source.resume()
   }
   ready?()
  }
 }
 deinit {
  pending?.cancel()
  for source in sources.values {source.cancel()}
 }
}

// Keep selection stable when newer renditions arrive. A disappearing file
// must also invalidate the previous item's approval UI and the player.
enum ReviewRefresh: Equatable {
 case stay, reload, fallbackToPreview, unavailable, openLatest
 static func action(selected:Int?, available:[Int], showingFinal:Bool, validFinal:Bool,
                    previous:[String]?, latest:[String]?) -> Self {
  guard let selected else{return available.isEmpty ? .stay : .openLatest}
  guard available.contains(selected) else{return .unavailable}
  if showingFinal && !validFinal {return .fallbackToPreview}
  guard let previous,let latest else{return .stay}
  return previous==latest ? .stay : .reload
 }
}
