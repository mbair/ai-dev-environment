#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
sed -e 's/let root = Bundle.main.bundleURL.deletingLastPathComponent()/let root = URL(fileURLWithPath:FileManager.default.currentDirectoryPath)/' -e '/^struct MoviePane/,$d' Mac/Desktop.swift > "$tmp/main.swift"
cat >> "$tmp/main.swift" <<'SW'
func waitFor(_ ok:()->Bool){
 let end=Date().addingTimeInterval(6)
 while !ok() && Date()<end { RunLoop.main.run(until:Date().addingTimeInterval(0.02)) }
 precondition(ok(),"Player timeout")
}
let m=DeskModel()
m.scan()
print("Versions",m.maps.keys)
guard m.maps.count>=5 else{exit(2)}
func jump(_ n:Int){
 m.select(m.cuts.first{$0.id==n})
 waitFor{m.player.currentItem?.status == .readyToPlay && m.pending==nil}
}
func position()->Int {Int((m.player.currentTime().seconds*30).rounded())}
func seekFrame(_ t:Int){
 var done=false
 m.player.seek(to:CMTime(value:Int64(t),timescale:30),toleranceBefore:.zero,toleranceAfter:.zero){done=$0}
 waitFor{done}
}
jump(5)
for t in [30,141,200,600,16290,30000,32400]{
 seekFrame(t)
 for n in [4,3,2,1,5]{
  jump(n)
  let f=position()
  print(t,n,f)
  precondition(m.maps[n]!.frames[f]==m.maps[5]!.frames[t] && m.player.rate==0)
 }
 precondition(position()==t)
}
jump(4);seekFrame(29500);jump(5)
precondition(m.message.contains("kivágtuk"))
jump(4);precondition(position()==29500)
m.player.isMuted=true; m.player.play(); waitFor{m.player.rate>0}
jump(5);waitFor{m.player.rate>0};m.player.pause()
print("OK")
SW
swiftc -target arm64-apple-macos14.0 -swift-version 5 -module-cache-path "$PWD/.local/modules-menu" "$tmp/main.swift" Mac/Scenes.swift -o "$tmp/test"
"$tmp/test"
