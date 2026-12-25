import Foundation
import CryptoKit

// Local observations only. Never persist an upload or publication decision.
struct YouTubeReview {
 static let labels=["4K lejátszás","Szerzői jogok","Hirdetésbarát besorolás","Bevételszerzés bekapcsolva","Köztes hirdetések"]
 static let empty=Array(repeating:false,count:labels.count)
 let video:String
 private let storageKey:String
 init?(channel:String,key:String,video:String){
  guard !channel.isEmpty,key.range(of:"^[0-9a-f]{64}$",options:.regularExpression) != nil,
        video.utf8.count==11,video.range(of:"^[a-zA-Z0-9_-]{11}$",options:.regularExpression) != nil else{return nil}
  self.video=video
  storageKey="privateReview.v1."+Data(SHA256.hash(data:Data((channel+"|"+key+"|"+video).utf8))).base64EncodedString()
 }
 var watch:URL {URL(string:"https://www.youtube.com/watch?v="+video)!}
 var ads:URL {URL(string:"https://studio.youtube.com/video/"+video+"/monetization/ads")!}
 var claims:URL {URL(string:"https://studio.youtube.com/video/"+video+"/claims")!}
 func save(_ flags:[Bool],in defaults:UserDefaults = .standard,now:Date=Date()){
  guard flags.count==Self.labels.count else{return}
  defaults.set(["time":now.timeIntervalSince1970,"flags":flags],forKey:storageKey)
 }
 func load(in defaults:UserDefaults = .standard,now:Date=Date())->[Bool]{
  guard let d=defaults.dictionary(forKey:storageKey),let stamp=d["time"] as? Double,
    (0..<86400).contains(now.timeIntervalSince1970-stamp),
    let flags=d["flags"] as? [Bool],flags.count==Self.labels.count else{return Self.empty}
  return flags
 }
}

struct ReleaseDelay:Identifiable {
 let id=UUID()
 let key,video:String
 let when:Int?
 let start:TimeInterval
 func remaining(_ now:TimeInterval)->Int { max(0,30-Int(max(0,now-start))) }
 func valid(_ now:TimeInterval,key:String,video:String)->Bool {
  now-start >= 30 && now-start < 32 && self.key==key && self.video==video && !video.isEmpty
 }
}

struct TransferNotice:Equatable {
 let id,title,detail:String
 let success:Bool
 init?(phase:String,active:Bool,lost:Bool,token:String,updated:Double,message:String) {
  let state=lost ? "interrupted":phase
  guard lost || (active ? phase=="processing":phase != "processing") else{return nil}
  switch state {
  case "processing":title="Feltöltés sikerült";detail="A YouTube még feldolgozza a privát videót és a feliratot."
  case "done":title="Feltöltés sikerült";detail="A YouTube feldolgozta a videót és a magyar feliratot. A feltöltés privátként történt."
  case "pending":title="Feltöltve · ellenőrzés szükséges";detail=message
  case "stopped":title="Feltöltés leállítva";detail=message
  case "interrupted":title="Az átvitel megszakadt";detail="Ellenőrizd a csomagot a Közzététel lapon."
  case "error":title="Hiba a feltöltés vagy ellenőrzés közben";detail=message
  default:return nil
  }
  success=state=="done" || state=="processing"
  id=token+"."+String(updated)+"."+state
 }
}
