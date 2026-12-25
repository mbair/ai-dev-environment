import Foundation
@main struct SourceTests {
    static func main() throws {
        func material(_ name:String,_ pending:Bool=false,_ size:Int64?=100)->SourceMaterial {
            SourceMaterial(url:URL(fileURLWithPath:"/tmp/"+name),name:(name as NSString).lastPathComponent,
                           section:name.hasPrefix("dm") ? "dm":"Szemből",bytes:size,pending:pending)
        }
        let video=material("iPhone/test.mov"),other=material("Olympus/test.mov")
        let photo=material("dm/ár.png"),missing=material("missing.mp4",false,nil)
        let base=[video,other,photo,missing], extra=material("added.mp4",true)
        precondition(SourceMaterial.localKey("/var/folders/a")==SourceMaterial.localKey("/private/var/folders/a"))
        precondition(SourceMaterial.localKey("/tmp/a")==SourceMaterial.localKey("/private/tmp/a"))
        precondition(SourceMaterial.localKey("/Volumes/tmp/a")=="/Volumes/tmp/a")
        var s=SourceSelection()
        s.updateOriginals(base+[photo])
        precondition(s.items.count==4 && s.selected.count==3 && !s.edited && s.size==300)
        precondition(s.visible("photo","AR")==[photo])
        s.toggle([other]);precondition(s.changesExisting && s.videoCount==1 && s.waiting.isEmpty)
        s.add([extra,extra,material("other.mp4",true,0)])
        precondition(s.waiting==[extra] && s.videoCount==2)
        s.updateOriginals(base)
        precondition(s.changesExisting && s.canUndo)
        s.toggle([video,other]);precondition(s.videoCount==3)
        s.undo();precondition(s.videoCount==2)
        s.toggle([extra]);precondition(s.waiting.isEmpty && !s.includes(extra))
        s.add([extra]);precondition(s.waiting.count==1 && s.includes(extra))
        s.reset();precondition(!s.edited && s.items==base)
        s.undo();precondition(s.edited && s.waiting.count==1)
        s.toggle(s.visible("photo",""));precondition(!s.includes(photo))
        s.toggle([missing]);precondition(!s.includes(missing))
        s.imported();precondition(!s.canUndo && !s.edited && s.items==base)
        var fresh=SourceSelection()
        fresh.add([extra]);fresh.toggle([extra])
        precondition(fresh.selected.isEmpty && !fresh.changesExisting && !fresh.edited)
        precondition(fresh.visible("omitted","")==[extra])
        print("Source selection, groups, additions, omissions, undo and reset OK")
    }
}
