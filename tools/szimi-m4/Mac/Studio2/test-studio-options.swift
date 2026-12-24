import Foundation

@main struct TestOptions {
    static func main() {
        var p = StudioPreferences()
        let prior = ["project":"test"]
        let choices = ["new", "old"]
        precondition(p.openingProject(previous:prior, projects:["test"], legacy:choices).project == "test")
        precondition(p.openingProject(previous:["legacy":"old"], projects:[], legacy:choices).legacy == "old")
        precondition(p.openingProject(previous:prior, projects:[], legacy:choices).legacy == "new")
        p.start = "latest"
        precondition(p.openingProject(previous:prior, projects:["test"], legacy:choices).legacy == "new")
        precondition(p.openingProject(previous:prior, projects:["test"], legacy:[]).project == "test")
        p.start = "sources"
        precondition(p.openingProject(previous:prior, projects:["test"], legacy:choices).project == "test")
        precondition(p.importAction == "prepare")
        p.autoPrepare = false
        precondition(p.importAction == "import")
        for value in StudioPreferences.skips {
            p.skipSeconds = value
            precondition(p.jump(from:40,duration:100,forward:true) == Double(40+value))
            precondition(p.jump(from:0.1,duration:20,forward:false) == 0)
            precondition(p.jump(from:19,duration:20,forward:true) == 20)
            precondition(p.jump(from:.nan,duration:20,forward:true) == 0)
        }
        precondition(StudioPreferences.rateLabel(1.25) == "1,25×")
        let append = StudioPreferences.appendingSignature
        precondition(append("A", "") == "A")
        precondition(append(" ", "C") == nil)
        precondition(append("Szia\n#teszt", "A\r\n") == "A\r\n\r\nSzia\r\n#teszt")
        precondition(append("Szia\n#teszt", "A\r\n\r\nSzia\r\n#teszt") == nil)
        for t in StudioTrial.allCases {
            precondition(t.blocked(hasProject:false,working:false,videos:1,seconds:60) != nil)
            precondition(t.blocked(hasProject:true,working:true,videos:1,seconds:60) != nil)
            precondition(t.blocked(hasProject:true,working:false,videos:1,seconds:60) == nil)
        }
        precondition(StudioTrial.hardware.blocked(hasProject:true,working:false,videos:2,seconds:60) != nil)
        precondition(StudioTrial.export.blocked(hasProject:true,working:false,videos:1,seconds:91) != nil)
        precondition(StudioTrial.branded.blocked(hasProject:true,working:false,videos:1,seconds:48) != nil)
        print("Studio options OK")
    }
}
