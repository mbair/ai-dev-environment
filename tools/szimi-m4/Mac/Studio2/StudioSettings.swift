import SwiftUI
import AppKit
import Combine

private enum SettingsPage: String, CaseIterable {
    case general = "Általános", media = "Importálás", playback = "Lejátszás", captions = "Feliratok"
    case youtube = "YouTube", health = "Mac és tárhely", advanced = "Haladó"
    var symbol: String {
        switch self {
        case .general: return "slider.horizontal.3"
        case .media: return "square.and.arrow.down"
        case .playback: return "play.rectangle"
        case .captions: return "captions.bubble"
        case .youtube: return "play.square.stack"
        case .health: return "laptopcomputer"
        case .advanced: return "wrench.and.screwdriver"
        }
    }
    var subtitle: String {
        switch self {
        case .general: return "Válaszd ki, hol folytatódjon a munka, amikor megnyitod a Studiót."
        case .media: return "A telefonról és az SD-kártyáról is csak másolat készül."
        case .playback: return "Az előzetes és a 4K-változat lejátszásához. Az export változatlan marad."
        case .captions: return "Az előzetes melletti szöveg megjelenése. Az SRT-fájl változatlan marad."
        case .youtube: return "A csatorna ellenőrzése és az adatlap előkészítése feltöltés nélkül."
        case .health: return "A helyi eszközök elérhetősége. A sebességet a Haladó lapon mérheted."
        case .advanced: return "Helyi próbák és fejlesztői eszközök. A próbavideók nem tölthetők fel."
        }
    }
}

/// A fixed read-only command. No project, video, draft, or consent is sent.
private struct AccountCheck: Decodable, Sendable {
    let name: String?
    let channel: String?
    let message: String
    var valid: Bool { !(channel ?? "").isEmpty }
    static func check(root: URL) async -> Self {
        await Task.detached(priority: .userInitiated) {
            let process = Process(), input = Pipe(), output = Pipe()
            process.executableURL = root.appendingPathComponent(".local/tools/venv/bin/python")
            process.arguments = ["-I", root.appendingPathComponent("Mac/Studio2/channel_delivery.py").path]
            process.standardInput = input
            process.standardOutput = output
            process.standardError = FileHandle.nullDevice
            do {
                try process.run()
                let timeout = DispatchWorkItem { if process.isRunning { process.terminate() } }
                DispatchQueue.global().asyncAfter(deadline: .now()+30, execute: timeout)
                defer { timeout.cancel() }
                try input.fileHandleForWriting.write(contentsOf: Data(#"{"action":"account"}"#.utf8))
                try input.fileHandleForWriting.close()
                let data = output.fileHandleForReading.readDataToEndOfFile()
                process.waitUntilExit()
                return try JSONDecoder().decode(Self.self, from: data)
            } catch {
                try? input.fileHandleForWriting.close()
                return Self(name:nil, channel:nil, message:"A csatorna nem érhető el. Ellenőrizd a kapcsolatot, majd próbáld újra.")
            }
        }.value
    }
}

private final class SettingsForm: ObservableObject {
    @Published var page: SettingsPage = .general
    @Published var draft: StudioPreferences
    @Published var problem: String
    @Published var saving = false
    @Published var discarding = false
    @Published var health: StudioHealth?
    @Published var inspecting = false
    @Published var account: AccountCheck?
    @Published var checking = false
    @Published var checkedAt: Date?
    @Published var pendingTrial: StudioTrial?
    @Published var pendingProject: String?
    @Published var pendingRevision: Int?
    let baseline: StudioPreferences
    init(_ initial:StudioPreferences, issue:String) {
        draft=initial
        baseline=initial
        problem=issue
    }
}

struct StudioSettings: View {
    @ObservedObject var model: StudioModel
    let root: URL
    let projects: URL
    @StateObject private var form: SettingsForm
    private let rose = StudioPalette.rose
    private let muted = Color(red:0.39,green:0.325,blue:0.32)
    private let green = Color(red:0.1,green:0.41,blue:0.31)
    private let surface = StudioPalette.paper
    private let blush = StudioPalette.secondarySurface
    private var changed: Bool { form.draft != form.baseline }

    init(model: StudioModel, root: URL, projects: URL) {
        self.model = model
        self.root = root
        self.projects = projects
        _form = StateObject(wrappedValue:SettingsForm(model.preferences,issue:model.preferencesIssue))
    }

    private func close() {
        guard !form.saving else { return }
        if changed { form.discarding = true } else { model.showSettings = false }
    }

    private func save() {
        guard changed, !form.saving, form.draft.signatureValid else { return }
        form.saving = true
        let value = form.draft
        Task {
            do {
                try await model.applyPreferences(value, expected:form.baseline)
                model.showSettings = false
            } catch {
                form.problem = error.localizedDescription
                form.saving = false
            }
        }
    }

    private func group<Content: View>(@ViewBuilder _ content: () -> Content) -> some View {
        VStack(alignment:.leading,spacing:12) { content() }
            .padding(.horizontal,16).padding(.vertical,14)
            .frame(maxWidth:.infinity,alignment:.leading)
            .background(surface,in:RoundedRectangle(cornerRadius:14))
            .overlay { RoundedRectangle(cornerRadius:14).strokeBorder(StudioPalette.outline).allowsHitTesting(false) }
    }
    private func label(_ name:String,_ info:String = "") -> some View {
        VStack(alignment:.leading,spacing:4) {
            Text(name).font(.system(size:14,weight:.semibold))
            if !info.isEmpty {
                Text(info).font(.system(size:13)).foregroundStyle(muted).fixedSize(horizontal:false,vertical:true)
            }
        }
    }
    private func option(_ title:String,_ detail:String, _ value:Binding<Bool>) -> some View {
        Toggle(isOn:value) { label(title,detail).frame(maxWidth:.infinity,alignment:.leading) }
            .toggleStyle(.switch).accessibilityLabel(title).accessibilityHint(detail)
    }
    private func note(_ text:String, _ icon:String = "info.circle") -> some View {
        HStack(alignment:.top,spacing:8) {
            Image(systemName:icon).foregroundStyle(rose)
            Text(text).foregroundStyle(muted).fixedSize(horizontal:false,vertical:true)
        }.font(.system(size:13)).padding(.horizontal,5)
    }
    private var sidebar: some View {
        VStack(alignment:.leading,spacing:4) {
            HStack(spacing:10) {
                Image(nsImage:NSApplication.shared.applicationIconImage).resizable().frame(width:36,height:36).accessibilityHidden(true)
                Text("Beállítások").font(.system(size:20,weight:.bold,design:.serif)).foregroundStyle(rose)
            }.padding(.horizontal,8).padding(.bottom,19)
            ForEach(SettingsPage.allCases,id:\.self) { item in
                if item == .health { Divider().padding(.vertical,8) }
                Button { form.page = item } label: {
                    HStack(spacing:10) {
                        Image(systemName:item.symbol).frame(width:21).accessibilityHidden(true)
                        Text(item.rawValue)
                        Spacer(minLength:0)
                    }
                    .font(.system(size:14,weight:item == form.page ? .semibold:.medium))
                    .padding(.horizontal,12).frame(height:38).contentShape(Rectangle())
                    .foregroundStyle(item == form.page ? Color.white:Color.primary)
                    .background(item == form.page ? rose:Color.clear,in:RoundedRectangle(cornerRadius:10))
                }.buttonStyle(.plain)
                 .accessibilityLabel(item.rawValue).accessibilityAddTraits(item == form.page ? .isSelected:[])
                 .accessibilityIdentifier("settings-\(item)")
            }
            Spacer()
            VStack(alignment:.leading,spacing:3) {
                Text("Szimi Studio 2").font(.system(size:13,weight:.semibold))
                Text("Fejlesztői változat").font(.caption)
                if let stamp=Bundle.main.object(forInfoDictionaryKey:"CFBundleVersion") as? String,stamp.count==14 {
                    let display=[0,4,6].map{String(stamp.dropFirst($0).prefix($0==0 ? 4:2))}.joined(separator:".")+"."
                    Text(display+" "+String(stamp.dropFirst(8).prefix(2))+":"+String(stamp.dropFirst(10).prefix(2)))
                        .font(.caption.monospacedDigit()).help("A telepített verzió készítési ideje")
                }
            }.foregroundStyle(muted).padding(.horizontal,12)
        }.padding(.horizontal,12).padding(.vertical,22).frame(width:204)
         .frame(maxHeight:.infinity).background(blush)
    }
    private var footer: some View {
        HStack(spacing:12) {
            Button("Alapértékek") { form.draft = StudioPreferences(); form.problem = model.preferencesIssue }
                .buttonStyle(.borderless).help("Az összes beállítást alaphelyzetbe hozza. A mentésig visszavonható.")
                .disabled(form.draft == StudioPreferences())
            if changed { Button("Visszavonás") { form.draft = form.baseline; form.problem = model.preferencesIssue }.buttonStyle(.borderless) }
            Spacer()
            if form.saving { ProgressView().controlSize(.small) }
            else if changed { Text("Még nincs mentve").foregroundStyle(rose).font(.callout) }
            Button(changed ? "Mégsem":"Bezárás", action:close).keyboardShortcut(.cancelAction)
            if changed {
                Button("Mentés",action:save).buttonStyle(.borderedProminent).controlSize(.large)
                    .keyboardShortcut("s",modifiers:.command).disabled(!form.draft.signatureValid)
            }
        }.padding(.horizontal,22).frame(height:56).background(surface)
    }
    var body: some View {
        VStack(spacing:0) {
            HStack(spacing:0) {
                sidebar
                Divider()
                VStack(alignment:.leading,spacing:0) {
                    VStack(alignment:.leading,spacing:5) {
                        Text(form.page.rawValue).font(.system(size:23,weight:.bold,design:.serif)).accessibilityAddTraits(.isHeader)
                        Text(form.page.subtitle).font(.system(size:13)).foregroundStyle(muted).fixedSize(horizontal:false,vertical:true)
                    }.padding(.horizontal,22).padding(.top,22).padding(.bottom,15)
                    ScrollView {
                        VStack(alignment:.leading,spacing:12) {
                            switch form.page {
                            case .general: general
                            case .media: media
                            case .playback: playback
                            case .captions: captions
                            case .youtube: youtube
                            case .health: workstation
                            case .advanced: advanced
                            }
                        }.frame(maxWidth:.infinity,alignment:.leading).padding(.horizontal,22).padding(.bottom,15)
                    }.id(form.page).frame(maxWidth:.infinity,maxHeight:.infinity)
                }
            }
            if !form.problem.isEmpty || !form.draft.signatureValid {
                Label(form.draft.signatureValid ? form.problem : "YouTube · Az elköszönés legfeljebb 1200 bájt lehet, a < és > jel nélkül.",
                      systemImage:"exclamationmark.triangle.fill")
                    .foregroundStyle(rose).font(.callout).padding(10).frame(maxWidth:.infinity,alignment:.leading).background(blush)
            }
            Divider()
            footer
        }.frame(width:876,height:562).background(StudioPalette.canvas).tint(rose)
         .preferredColorScheme(.light).disabled(form.saving).interactiveDismissDisabled(changed || form.saving)
         .confirmationDialog("Bezárod mentés nélkül?",isPresented:$form.discarding,titleVisibility:.visible) {
             Button("Módosítások elvetése",role:.destructive) { model.showSettings = false }
             Button("Szerkesztés folytatása",role:.cancel) {}
         } message: { Text("A korábban mentett beállítások maradnak érvényben.") }
         .confirmationDialog("Indulhat a helyi próba?",isPresented:Binding(get:{form.pendingTrial != nil},set:{ if !$0 { form.pendingTrial = nil }}),titleVisibility:.visible,presenting:form.pendingTrial) { trial in
             Button("Próba indítása") { runTrial(trial) }
             Button("Mégsem",role:.cancel) {}
         } message: { trial in Text(trial.name + " · " + trial.duration + ". A tesztprojektben új fájl készül.") }
    }

    private var activeFolder: URL? {
        model.legacyURL ?? model.project.map { projects.appendingPathComponent($0.id) }
    }
    private func folder(_ title:String,_ symbol:String,_ url:URL) -> some View {
        Button {
            if !NSWorkspace.shared.open(url) { form.problem = "A mappa nem nyitható meg. Ellenőrizd az elérhetőségét." }
        } label: { Label(title,systemImage:symbol) }
            .help(url.path)
    }
    @ViewBuilder private var general: some View {
        group {
            label("A Studio indításakor")
            Picker("Kezdőnézet",selection:$form.draft.start) {
                Text("Legutóbbi projekt").tag("resume")
                Text("Legfrissebb Haul").tag("latest")
                Text("Felvételek").tag("sources")
            }.pickerStyle(.segmented).labelsHidden()
            Text(form.draft.start == "latest" ? "A legújabb Haul legfrissebb előzetesével indulsz." :
                 form.draft.start == "sources" ? "A legutóbbi projekt fájljaihoz érkezel." :
                 "A legutóbbi projekt nyílik meg. Haul esetén a legújabb előzetest mutatjuk.")
                .font(.system(size:13)).foregroundStyle(muted).fixedSize(horizontal:false,vertical:true)
            Divider()
            option("Az elkészült előzetes megnyitása","A Feldolgozás lapról automatikusan átlépsz az új vágáshoz.",$form.draft.autoOpenReview)
        }
        group {
            HStack(spacing:12) {
                Image(systemName:"folder.fill").font(.title2).foregroundStyle(rose)
                VStack(alignment:.leading,spacing:3) {
                    Text("Aktuális projekt").font(.caption).foregroundStyle(muted)
                    Text(model.legacyURL.map{$0.lastPathComponent + " · Haul"} ?? model.project?.title ?? "Nincs kiválasztva")
                        .font(.system(size:15,weight:.semibold)).lineLimit(1).truncationMode(.middle)
                }
                Spacer()
                if let url = activeFolder { folder("Megnyitás","arrow.up.forward.square",url) }
            }
            if let cut = model.cut, let h = model.haul, h.cut == cut {
                Divider()
                HStack {
                    Label("v\(cut.id)",systemImage:"film")
                    Spacer()
                    Text("\(h.videos) videó  ·  \(h.photos) kép")
                    Spacer()
                    Label(h.final ? "4K60 elkészült" : "Nincs igazolt 4K60",systemImage:h.final ? "checkmark.circle.fill":"info.circle")
                        .foregroundStyle(h.final ? green:muted)
                }.font(.system(size:13,weight:.medium))
            }
        }
        note("A beállítások ezen a Macen maradnak. A módosítások mentés után lépnek életbe.","lock")
    }
    @ViewBuilder private var media: some View {
        group {
            label("Kezdeti fájlszűrő","Az USB-eszköz és a helyi fájlok kiválasztásakor is átállíthatod.")
            Picker("Kezdeti fájlszűrő",selection:$form.draft.importKind) {
                Text("Minden média").tag("all")
                Text("Videók").tag("video")
                Text("Fotók és blokkok").tag("photo")
            }.pickerStyle(.segmented).labelsHidden()
            Divider()
            option("Almappák beolvasása","SD-kártyán így a DCIM alatti mappákból is előkerülnek a felvételek.",$form.draft.includeSubfolders)
        }
        group {
            option("Feldolgozás az import után","Egy kameránál előzetes és magyar átirat készülhet. Több kameránál a Studio összeveti a felvételeket.",$form.draft.autoPrepare)
            Divider()
            Label(form.draft.autoPrepare ? "Másolás → ellenőrzés → feldolgozás" : "Másolás → ellenőrzés → kézi indítás",systemImage:"arrow.triangle.branch")
                .font(.system(size:14,weight:.medium)).foregroundStyle(rose)
        }
        note("Az eredeti fájlok a készüléken maradnak. A mikrofont minden felvételnél külön kell ellenőrizni.","checkmark.shield")
    }
    @ViewBuilder private var playback: some View {
        group {
            label("Alapértelmezett sebesség")
            Picker("Lejátszás sebessége",selection:$form.draft.playbackRate) {
                ForEach(StudioPreferences.rates,id:\.self) { rate in Text(StudioPreferences.rateLabel(rate)).tag(rate) }
            }.pickerStyle(.segmented).labelsHidden()
            Divider()
            label("Ugrás előre és hátra")
            Picker("Ugrás hossza",selection:$form.draft.skipSeconds) {
                ForEach(StudioPreferences.skips,id:\.self) { n in Text("\(n) mp").tag(n) }
            }.pickerStyle(.segmented).labelsHidden()
        }
        group {
            HStack {
                label("Lejátszási hangerő")
                Spacer()
                Text("\(Int((form.draft.volume*100).rounded()))%").monospacedDigit().foregroundStyle(rose)
            }
            HStack {
                Image(systemName:"speaker.fill")
                Slider(value:$form.draft.volume,in:0...1,step:0.01).accessibilityLabel("Lejátszási hangerő")
                Image(systemName:"speaker.wave.3.fill")
            }.foregroundStyle(muted)
        }
        note("A hangerő csak a Studio előzetesére vonatkozik. A Mac hangereje és a videó hangkeverése változatlan marad.","speaker.wave.2")
    }
    @ViewBuilder private var captions: some View {
        group {
            option("Feliratpanel az előzetes mellett","Egy mondatra kattintva rögtön a jelenethez ugorhatsz.",$form.draft.showCaptions)
            Divider()
            option("Az aktuális mondat követése","Lejátszás közben a panel automatikusan továbbgördül.",$form.draft.followCaptions)
            Divider()
            option("Időkódok megjelenítése","Minden mondat mellett látszik a kezdési idő.",$form.draft.showTimecodes)
        }
        group {
            HStack {
                label("Betűméret")
                Spacer()
                Picker("Felirat betűmérete",selection:$form.draft.captionSize) {
                    ForEach(StudioPreferences.captionSizes,id:\.self) { n in Text("\(n) pt").tag(n) }
                }.pickerStyle(.segmented).labelsHidden().frame(width:308)
            }
            HStack(alignment:.firstTextBaseline,spacing:12) {
                if form.draft.showTimecodes { Text("00:12").monospacedDigit().font(.callout).foregroundStyle(rose) }
                Text("Sziasztok, és üdvözöllek titeket a csatornámon!").font(.system(size:CGFloat(form.draft.captionSize)))
            }.padding(12).frame(maxWidth:.infinity,alignment:.leading).background(blush,in:RoundedRectangle(cornerRadius:9))
        }
        if !form.draft.showCaptions { note("A panelt az előzetesnél egy kattintással újra megjelenítheted.") }
    }
    private func checkGoogle() {
        guard !form.checking else { return }
        form.checking = true
        form.account = nil
        form.checkedAt = nil
        Task {
            let result = await AccountCheck.check(root:root)
            form.account = result
            form.checkedAt = Date()
            form.checking = false
        }
    }
    @ViewBuilder private var youtube: some View {
        group {
            HStack(spacing:12) {
                Image(systemName:form.account?.valid == true ? "checkmark.circle.fill":"person.crop.circle")
                    .font(.title2).foregroundStyle(form.account?.valid == true ? green:rose)
                VStack(alignment:.leading,spacing:4) {
                    if let checked = form.account, checked.valid {
                        Text(checked.name.flatMap { $0.isEmpty ? nil : $0 } ?? "YouTube-csatorna").font(.headline)
                        if let at = form.checkedAt { Text("Ellenőrizve · " + at.formatted(date:.omitted,time:.shortened)).foregroundStyle(green) }
                    } else {
                        label("YouTube-csatorna", form.checking ? "Kapcsolódás a Google-hoz…" : form.account?.message ?? "Csak kérésre kapcsolódik a Google-hoz.")
                    }
                }
                Spacer()
                if form.checking { ProgressView().controlSize(.small) }
                else { Button(form.account == nil ? "Kapcsolat ellenőrzése":"Újraellenőrzés",action:checkGoogle) }
            }
            Divider()
            HStack {
                label("Adatlap megnyitása","A Haul szerkesztőjének kezdőnézete.")
                Spacer()
                Picker("Szerkesztő kezdőnézete",selection:$form.draft.fullTextEditor) {
                    Text("Mezők").tag(false)
                    Text("Teljes szöveg").tag(true)
                }.pickerStyle(.segmented).labelsHidden().frame(width:226)
            }
        }
        group {
            HStack {
                label("Saját elköszönés és hashtagek")
                Spacer()
                Text("\(form.draft.youtubeSignature.utf8.count) / 1200 bájt").font(.caption.monospacedDigit()).foregroundStyle(form.draft.signatureValid ? muted:rose)
            }
            ZStack(alignment:.topLeading) {
                TextEditor(text:$form.draft.youtubeSignature).font(.system(size:14)).scrollContentBackground(.hidden)
                    .padding(6).frame(height:82).background(StudioPalette.canvas.opacity(0.6),in:RoundedRectangle(cornerRadius:8))
                    .accessibilityLabel("Menthető elköszönés és hashtagek")
                if form.draft.youtubeSignature.isEmpty {
                    Text("Például egy elköszönés, közösségi linkek vagy #bevásárlás")
                        .foregroundStyle(muted).padding(.horizontal,12).padding(.vertical,8).allowsHitTesting(false)
                }
            }
            Text("Az adatlapon a „Sablon hozzáadása” gombbal illesztheted be. A meglévő szöveg megmarad.")
                .font(.system(size:13)).foregroundStyle(muted).fixedSize(horizontal:false,vertical:true)
        }
        note("A csatorna ellenőrzése nem küld videót. A privát feltöltést és a közzétételt mindig külön kell jóváhagynod.","lock.shield")
    }
    private func examine() async {
        guard !form.inspecting else { return }
        form.inspecting = true
        let result = await StudioHealth.inspect(root:root, projects:projects)
        form.health = result
        form.inspecting = false
    }
    private func check(_ title:String,_ status:Bool?, failure:String = "Nem található") -> some View {
        HStack(spacing:7) {
            Image(systemName:status == true ? "checkmark.circle.fill":"exclamationmark.circle")
                .foregroundStyle(status == true ? green:rose).accessibilityHidden(true)
            Text(title).font(.system(size:13,weight:.medium))
            if status != true {
                Text(status == nil ? "Nem ismert":failure).font(.caption).foregroundStyle(rose)
            }
        }.frame(maxWidth:.infinity,alignment:.leading).accessibilityElement(children:.combine)
         .accessibilityValue(status == true ? "Elérhető":"")
    }
    private func bytes(_ value:Int64) -> String {
        ByteCountFormatter.string(fromByteCount:value,countStyle:.file)
    }
    private var workstation: some View {
        VStack(alignment:.leading,spacing:12) {
            if let h = form.health {
                group {
                    HStack {
                        Image(systemName:"laptopcomputer").font(.title2).foregroundStyle(rose)
                        label(h.cpu + "   ·   \(h.memoryBytes / 1_073_741_824) GB memória")
                        Spacer()
                        Button { Task { await examine() } } label: { Label("Frissítés",systemImage:"arrow.clockwise") }
                            .disabled(form.inspecting)
                    }
                    if let free = h.diskFreeBytes, let total = h.diskTotalBytes, total > 0 {
                        VStack(alignment:.leading,spacing:7) {
                            HStack {
                                Text("\(bytes(free)) szabad").font(.system(size:14,weight:.semibold))
                                Spacer()
                                Text("Összesen \(bytes(total))").foregroundStyle(muted)
                            }
                            ProgressView(value:min(1,max(0,1-Double(free)/Double(total))))
                                .accessibilityLabel("Foglalt tárhely")
                            if free < 20_000_000_000 { Text("Nagyobb import előtt ellenőrizd a tárhelyigényt.").foregroundStyle(rose) }
                        }
                    } else { Text("A szabad tárhely most nem olvasható.").foregroundStyle(muted) }
                }
                group {
                    label("Helyi feldolgozás")
                    LazyVGrid(columns:[GridItem(.flexible()),GridItem(.flexible())],alignment:.leading,spacing:11) {
                        check("Metal",h.metalDevice != nil,failure:"Itt nem látható")
                        check("FFmpeg és FFprobe",h.ffmpeg)
                        check("HEVC kódolás",h.hardwareHEVC,failure:"Nem igazolt")
                        check("HEVC dekódolás",h.hardwareHEVCDecode,failure:"Nem igazolt")
                        check("MLX Whisper",h.whisper)
                        check("large-v3 modell",h.whisperModel)
                        check("Apple Vision OCR",h.visionOCR)
                        check("Remotion és Node",h.remotion)
                        check("Chrome",h.chromium)
                        check("Projektmappa",h.projectsReady,failure:"Nem írható")
                    }
                }
                note("A beszéd és a blokkfotók feldolgozása a Macen történik. Ezen a lapon nincs felhős AI-hívás.","lock")
            } else {
                ProgressView("Helyi eszközök ellenőrzése…").frame(maxWidth:.infinity).padding(.top,40)
            }
        }.task { if form.health == nil { await examine() } }
    }
    private func reason(_ trial:StudioTrial) -> String? {
        trial.blocked(hasProject:model.project != nil,working:model.isWorking || model.scanningFiles,
                      videos:model.project?.assets.filter{$0.role == "video"}.count ?? 0,seconds:model.activeRevision?.duration)
    }
    private func runTrial(_ trial: StudioTrial) {
        guard !changed, model.selected == form.pendingProject, model.activeRevision?.id == form.pendingRevision,
              reason(trial) == nil else {
            form.problem = "A projekt állapota megváltozott. Ellenőrizd újra a kiválasztott próbát."
            return
        }
        model.showSettings = false
        switch trial {
        case .hardware: model.benchmark()
        case .graphics: model.brandSample()
        case .branded: model.brandTrial()
        case .export: model.exportTrial()
        }
    }
    private func trialRow(_ trial:StudioTrial) -> some View {
        HStack {
            Text(trial.name).font(.system(size:14,weight:.medium))
            Text(trial.duration).font(.callout.monospacedDigit()).foregroundStyle(muted)
            Spacer()
            if model.project == nil { Image(systemName:"lock").foregroundStyle(muted).accessibilityLabel("Tesztprojekt kell hozzá") }
            else if let reason = reason(trial) { Text(reason).foregroundStyle(muted).font(.callout) }
            else if !changed {
                Button("Indítás…") {
                    form.pendingProject = model.selected
                    form.pendingRevision = model.activeRevision?.id
                    form.pendingTrial = trial
                }.accessibilityLabel(trial.name + " indítása")
            }
        }.frame(minHeight:24)
    }
    @ViewBuilder private var advanced: some View {
        group {
            if model.project == nil {
                label("Próbák tesztprojektekben","Válassz tesztprojektet a felső projektmenüből. Egy kész Haul-videón nem futtatunk próbát.")
            } else {
                label("Helyi próbák",model.project?.title ?? "")
                if changed { Text("A próba előtt mentsd vagy vond vissza a módosításaidat.").foregroundStyle(rose) }
            }
            Divider()
            ForEach(StudioTrial.allCases,id:\.self) { trialRow($0) }
        }
        group {
            HStack {
                folder("Tesztprojektek","folder",projects)
                let logs = projects.deletingLastPathComponent().appendingPathComponent("logs")
                if FileManager.default.fileExists(atPath:logs.path) { folder("Naplók","doc.text",logs) }
                Spacer()
                Button("Eredeti Studio megnyitása") {
                    let app = root.appendingPathComponent("Szimi Studio.app")
                    if !NSWorkspace.shared.open(app) { form.problem = "Az eredeti Studio nem található a telepítési mappában." }
                }
            }
            Text("Az eredeti alkalmazás külön nyílik meg. A tesztprojektek és a beállításaik itt maradnak.")
                .font(.system(size:13)).foregroundStyle(muted).fixedSize(horizontal:false,vertical:true)
        }
        note("A helyi munkás feldolgozás közben védi a Macet az üresjárati elalvástól. A fedelet hagyd nyitva.","moon.zzz")
    }
}
