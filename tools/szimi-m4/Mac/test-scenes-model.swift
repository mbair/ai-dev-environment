import Foundation

// Isolated, deterministic tests of the exact shared model used by both apps.
// No Desktop.swift source extraction, AVPlayer startup or real project access.
@main struct SceneModelTests {
 static func main() throws {
  let fm=FileManager.default
  let root=fm.temporaryDirectory.appendingPathComponent("studio-scene-model-"+UUID().uuidString)
  let v1=root.appendingPathComponent("Munka/v1")
  let v5=root.appendingPathComponent("Munka/v5")
  try fm.createDirectory(at:v1,withIntermediateDirectories:true)
  try fm.createDirectory(at:v5,withIntermediateDirectories:true)
  func write(_ data:[String:Any],_ url:URL) throws {
   try JSONSerialization.data(withJSONObject:data).write(to:url,options:.atomic)
  }
  try write(["fps":30,"length":930,"spans":[[0,600]]],v1.appendingPathComponent("edit.json"))
  try write(["fps":30,"length":830,"spans":[[0,200],[300,600]]],v1.appendingPathComponent("edit2.json"))
  try write(["fps":30,"length":950,"spans":[[0,600]],"hook":[180,210],"montage":[10]],v5.appendingPathComponent("plan.json"))
  guard let one=Scenes(root,1,930),let two=Scenes(root,2,830),let five=Scenes(root,5,950) else{fatalError("Fixture mapping failed")}
  precondition(one.frames.first == -330 && one.frames.last == -1)
  precondition(two.frames.count==830 && !two.frames.contains(250))
  for key in [-330,-180,-1,0,50,150,199,300,599] {
   for map in [one,two,five] {
    let (index,exact)=map.locate(key)
    precondition(exact && map.frames[index]==key)
   }
  }
  let (near,exact)=two.locate(250)
  precondition(!exact && two.frames[near]==300)
  let duplicated=five.frames.enumerated().filter{$0.element==150}.map{ $0.offset }
  precondition(duplicated.count==2 && five.locate(150).0==duplicated.last)
  precondition(Scenes(root,5,949)==nil)
  try write(["fps":30,"length":930,"spans":[[600,0]]],v1.appendingPathComponent("edit.json"))
  precondition(Scenes(root,1,930)==nil)
  let repeated=[[4000,8000],[0,10000],[5000,7000]]
  let same=SourceTimeline.map(9.5,from:repeated,to:repeated)
  precondition(same.1 && same.0==9.5)
  let moved=SourceTimeline.map(9.5,from:repeated,to:[[4000,8000],[0,2000],[3000,10000],[5000,7000]])
  precondition(moved.1 && moved.0==8.5)
  let missingOccurrence=SourceTimeline.map(14.5,from:repeated,to:[[0,10000]])
  precondition(!missingOccurrence.1 && missingOccurrence.0==5.5)
  let cut=SourceTimeline.map(9.5,from:repeated,to:[[0,5000],[6500,10000]])
  precondition(!cut.1 && cut.0==4.999)
  precondition(!SourceTimeline.map(.infinity,from:repeated,to:repeated).1)
  precondition(!SourceTimeline.map(1,from:[[0,1]],to:[[2,1]]).1)
  print("Scene model OK: exact, missing, duplicated, invalid, occurrence-aware version mapping")
 }
}
