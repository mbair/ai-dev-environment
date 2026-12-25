import Foundation
@main struct ReviewTest {
 static func main(){
  let store=UserDefaults(suiteName:"test."+UUID().uuidString)!
  let key=String(repeating:"a",count:64)
  let id="abc-xyz_123"
  let review=YouTubeReview(channel:"demo",key:key,video:id)!
  let delay=ReleaseDelay(key:key,video:id,when:nil,start:100)
  precondition(delay.remaining(100)==30 && delay.remaining(129.9)==1)
  precondition(!delay.valid(129.9,key:key,video:id))
  precondition(delay.valid(130,key:key,video:id))
  precondition(!delay.valid(133,key:key,video:id))
  precondition(!delay.valid(130,key:"other",video:id))
  precondition(!delay.valid(130,key:key,video:"other"))
  func notice(_ phase:String,_ active:Bool=false,_ lost:Bool=false)->TransferNotice? {
   TransferNotice(phase:phase,active:active,lost:lost,token:"test",updated:123,message:"test")
  }
  precondition(notice("video",true)==nil && notice("paused",true)==nil)
  precondition(notice("processing",true)?.success==true)
  precondition(notice("processing",true)?.id != notice("done")?.id)
  precondition(notice("done")?.success==true && notice("done",true)==nil)
  precondition(notice("video",true,true)?.success==false)
  for phase in ["error","pending","stopped"]{precondition(notice(phase)?.success==false)}
  let now=Date()
  let flags=[true,false,true,false,true]
  review.save(flags,in:store,now:now)
  precondition(review.load(in:store,now:now)==flags)
  for other in [YouTubeReview(channel:"other",key:key,video:id),YouTubeReview(channel:"demo",key:String(repeating:"b",count:64),video:id),YouTubeReview(channel:"demo",key:key,video:"abc-xyz_456")]{
   precondition(other!.load(in:store)==YouTubeReview.empty)
  }
  for delta in [-1.0,86400.0] {precondition(review.load(in:store,now:now.addingTimeInterval(delta))==YouTubeReview.empty)}
  precondition(YouTubeReview(channel:"demo",key:key,video:"../redirect")==nil)
  precondition(review.ads.path=="/video/"+id+"/monetization/ads" && review.watch.query=="v="+id)
  print("YouTube review isolation, expiry and targets OK")
 }
}
