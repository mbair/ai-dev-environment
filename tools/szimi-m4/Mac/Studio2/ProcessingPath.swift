import SwiftUI
import AVKit

struct CaptionCorrection: View {
    @ObservedObject var model: StudioModel
    var body: some View {
        let text=model.correctedText.trimmingCharacters(in:.whitespacesAndNewlines)
        VStack(alignment:.leading,spacing:14) {
            Text("Felirat javítása").font(.title2.bold())
            Text("A javítás új videóverzióba kerül. A kép és a hang változatlan marad.").foregroundStyle(.secondary)
            TextEditor(text:$model.correctedText).scrollContentBackground(.hidden)
                .padding(6).background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:8)).frame(height:100)
            if !model.error.isEmpty { Text(model.error).foregroundStyle(.red).lineLimit(4).textSelection(.enabled) }
            HStack {
                Button("Mégsem"){model.correctingCaption=false}.keyboardShortcut(.cancelAction)
                Spacer()
                if model.busy { ProgressView().controlSize(.small) }
                Button("Javítás mentése"){model.correctCaption()}.buttonStyle(.borderedProminent)
                    .disabled(model.selectedLine==nil || text.isEmpty || text==model.selectedLine?.text)
            }
        }.disabled(model.isWorking).interactiveDismissDisabled(model.isWorking)
            .padding(24).frame(width:500).background(StudioPalette.canvas)
    }
}

// Pure routing. A pending selection must never silently process the old assets.
enum PreparationStep: Equatable {
    case start, selectFiles, restore, addVideo, needAudio, oneAudible, process, chooseCamera, retryPhotos, verifyPrices, preview, running
}
struct PreparationState {
    var running = false, pending = false, interruptedImport = false, importFailed = false
    var videos = 0, photos = 0, readable = 0, products = 0
    var analyzed = false, revision = false, scanAttempted = false
    var audible: Int?
    var next: PreparationStep {
        if running { return .running }
        if pending { return .start }
        if interruptedImport { return .restore }
        if importFailed || videos + photos == 0 { return .selectFiles }
        if videos > 0 && !revision, let audible, audible < min(videos,2) {
            if photos > readable && !scanAttempted {return .process}
            return audible == 0 ? .needAudio : .oneAudible
        }
        if videos > 0 && !revision { return videos > 1 && analyzed ? .chooseCamera : .process }
        if photos > readable && !scanAttempted { return .process }
        if photos > readable && readable == 0 { return .retryPhotos }
        if readable > 0 && products == 0 && revision { return .verifyPrices }
        return revision ? .preview : .addVideo
    }
}

extension StudioModel {
    var preparation: PreparationState {
        let videos = project?.assets.filter { $0.role == "video" }.count ?? 0
        let photos = project?.assets.filter { $0.role == "receiptCandidate" }.count ?? 0
        let lastImport = project?.jobs.last { $0.kind == "import" }
        let failure = lastImport.map { ["failed","interrupted"].contains($0.status) } ?? false
        let docs = receiptReport()
        let recent = project?.jobs.last { ["receipt-scan","import"].contains($0.kind) }
        return PreparationState(running:isWorking || scanningFiles, pending:basket.edited,
            interruptedImport:sourceRecovery != nil, importFailed:failure,
            videos:videos, photos:photos, readable:docs.filter { !$0.lines.isEmpty }.count,
            products:project?.receiptRows?.filter { $0.verified && $0.kind=="product" }.count ?? 0,
            analyzed:project?.analysis != nil, revision:activeRevision != nil,
            scanAttempted:recent?.kind == "receipt-scan" || !docs.isEmpty,
            audible:project?.assets.filter(\.audible).count)
    }

    var sourcePlan: String {
        let videos=basket.videoCount, photos=basket.selected.count-videos
        if videos+photos==0 { return "Adj hozzá videót és ha van, blokkfotót. Az indításig szabadon válogathatsz." }
        if needsSourceCopy && videos==0 { return "Az új vágáshoz jelölj ki legalább egy videót." }
        if !needsSourceCopy && activeRevision != nil && photos>0 {
            return "Beolvasom az új képeket. A meglévő vágás és a felirat megmarad."
        }
        let ocr=photos>0 ? "Blokkok beolvasása → " : ""
        if videos==0 { return "Blokkok beolvasása → árak ellenőrzése. A felirathoz később adj hozzá videót." }
        if videos>1 { return ocr+"Kép és hang összevetése → Forrásválasztás → Magyar felirat és előzetes." }
        return ocr+"Magyar felirat → Szünetek keresése → 720p előzetes. A kivágásokról te döntesz."
    }

    // The pinned primary action follows the preference. Once the files are
    // imported the next step is processing, irrespective of this preference.
    var sourceStartPlan:String {
        guard !preferences.autoPrepare, !basket.selected.isEmpty,
              !needsSourceCopy || basket.videoCount>0 else{return sourcePlan}
        return "Csak másolás és ellenőrzés. A feldolgozást később külön indíthatod."
    }

    func processImported() {
        guard let p=project, legacyURL==nil, !isWorking, !scanningFiles,
              sourceRecovery==nil, !basket.edited, !needsSourceCopy, !p.assets.isEmpty,
              p.jobs.last(where:{$0.kind=="import"})?.status=="succeeded",
              preparation.next == .process else {return}
        stage = .processing
        launch(["process",p.id]){_ in}
    }

    func beginSelection(prepare:Bool) {
        if needsSourceCopy { startSelection(prepare:prepare) }
        else { importSelected(prepare:prepare) }
    }
}

// Show the scope of the next click even when browsing an older, completed Haul.
struct SourcePlanBar: View {
    @ObservedObject var model: StudioModel
    var body: some View {
        let copy=model.needsSourceCopy
        let automatic=model.preferences.autoPrepare
        HStack(spacing:10) {
            Image(systemName:copy ? "folder.badge.plus":(automatic ? "wand.and.stars":"square.and.arrow.down"))
                .font(.title3).foregroundStyle(StudioPalette.rose)
            VStack(alignment:.leading,spacing:3) {
                Text(copy ? "Külön projekt a kijelölt fájlokból" : (automatic ? "Importálás és feldolgozás" : "Csak importálás"))
                    .font(.callout.weight(.semibold))
                Text(model.sourceStartPlan).font(.callout).fixedSize(horizontal:false,vertical:true)
            }
            Spacer(minLength:4)
            if !model.basket.selected.isEmpty {
                Button(copy ? (automatic ? "Csak importálás külön projektbe":"Feldolgozás külön projektben") :
                        (automatic ? "Csak importálás" : "Importálás és feldolgozás")) {
                    model.beginSelection(prepare:!automatic)
                }.disabled(model.isWorking || model.scanningFiles || (copy && model.basket.videoCount==0))
                 .help(automatic ? "Csak a helyi másolatokat készítem el és ellenőrzöm. A feldolgozást később is indíthatod." :
                       "Egyszeri indítás a mentett importbeállítás módosítása nélkül.")
                 .accessibilityIdentifier("source-alternative")
            }
        }.padding(.horizontal,13).padding(.vertical,8)
         .background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:12))
         .overlay {RoundedRectangle(cornerRadius:12).strokeBorder(StudioPalette.outline)}
    }
}

// No estimated overall percentage. Each stage reports its own worker state or
// evidence from the selected project, including partial OCR results.
struct ProcessingPath: View {
    @ObservedObject var model: StudioModel
    let project: Project
    private enum Phase { case waiting, active, done, decision, skipped, problem }
    private func tile(_ title:String, _ symbol:String, _ phase:Phase, _ detail:String)->some View {
        let color:Color
        let status:String
        switch phase {
        case .waiting: color = .secondary; status = "Várakozik"
        case .skipped: color = .secondary; status = "Kihagyva"
        case .active: color = StudioPalette.rose; status = "Folyamatban"
        case .done: color = Color(red:0.13,green:0.42,blue:0.31); status = "Kész"
        case .decision: color = StudioPalette.rose; status = "Ellenőrizd"
        case .problem: color = Color(red:0.65,green:0.28,blue:0.06); status = "Figyelmet igényel"
        }
        return VStack(alignment:.leading,spacing:6) {
            HStack(spacing:5) {
                Image(systemName:symbol).foregroundStyle(color)
                Text(title).font(.callout.weight(.semibold))
                Spacer(minLength:0)
                if phase == .active { ProgressView().controlSize(.small) }
                if phase == .done { Image(systemName:"checkmark.circle.fill").foregroundStyle(color) }
                if phase == .problem { Image(systemName:"exclamationmark.triangle.fill").foregroundStyle(color) }
            }
            Text(detail).font(.caption.weight(.medium)).foregroundStyle(color)
                .monospacedDigit().fixedSize(horizontal:false,vertical:true)
        }.padding(11).frame(maxWidth:.infinity,maxHeight:.infinity,alignment:.topLeading)
         .background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:12))
         .overlay {RoundedRectangle(cornerRadius:12).strokeBorder(phase == .active ? color:StudioPalette.outline)}
         .accessibilityElement(children:.ignore).accessibilityLabel(title+", "+status+", "+detail)
    }
    var body: some View {
        let state=model.preparation
        let job=model.currentJob
        let live=["running","queued"].contains(job?.status ?? "") ? job?.kind : nil
        let failed=["failed","interrupted"].contains(job?.status ?? "") ? job?.kind : nil
        let sub=model.activeRevision?.artifacts.contains{$0.kind=="draftSubtitle" && $0.verified} == true && !model.lines.isEmpty
        let film=model.activeRevision?.artifacts.contains{$0.kind=="technicalPreview" && $0.verified} == true
        let missing=state.scanAttempted && state.readable<state.photos
        let copied = !project.assets.isEmpty && project.assets.allSatisfy(\.verified) && !state.importFailed
        let pauses=model.activeRevision?.plan?.pauses?.count ?? 0
        HStack(alignment:.top,spacing:7) {
            tile("Helyi másolat","folder",live=="import" ? .active : state.importFailed ? .problem : copied ? .done:.waiting,
                 live=="import" ? "Másolás és ellenőrzés" : state.importFailed ? "Hiányos import" : copied ? "\(project.assets.count) ellenőrzött fájl":"Fájlokra vár")
            tile("Blokkfotók","doc.text.viewfinder",live=="receipt-scan" ? .active : state.photos==0 ? .skipped : missing ? .problem : state.readable>0 ? .done:.waiting,
                 live=="receipt-scan" ? "Szövegfelismerés" : state.photos==0 ? "Nincs kép" : "\(state.readable)/\(state.photos) olvasható kép")
            tile("Kép és hang","waveform",live=="analysis" ? .active : state.revision ? .done : state.next == .needAudio ? .problem : state.next == .oneAudible ? .decision : failed=="analysis" ? .problem : state.analyzed ? .decision : state.videos==1 ? .done:.waiting,
                 live=="analysis" ? "Összehasonlítás" : state.revision ? "Forrás kiválasztva" : state.next == .needAudio ? "Nincs hangsáv" : state.next == .oneAudible ? "Egy hangos videó" : failed=="analysis" ? "Ellenőrizd a hangot" : state.analyzed ? "Válassz forrást" : state.videos==1 ? "Egy felvétel" : state.videos==0 ? "Videóra vár":"Szinkronvizsgálat")
            tile("Magyar felirat","captions.bubble",live=="draft" ? .active : sub ? .done : failed=="draft" || state.revision ? .problem:.waiting,
                 live=="draft" ? (job?.asrCheckpoint != nil ? "Átirat feldolgozva":"Beszédfelismerés") : sub ? "\(model.lines.count) feliratsor" : failed=="draft" || state.revision ? "Nincs kész felirat":"A főhangból készül")
            tile("Vágás és előzetes","scissors",live=="draft" && job?.asrCheckpoint != nil ? .active : film ? .done : failed=="draft" ? .problem:.waiting,
                 live=="draft" && job?.asrCheckpoint != nil ? "Előzetes készül" : film ? (pauses>0 ? "\(pauses) javasolt szünet":"Előzetes kész") : "720p munkaváltozat")
        }.fixedSize(horizontal:false,vertical:true)
    }
}

struct ProcessingNext: View {
    @ObservedObject var model: StudioModel
    var body: some View {
        let state=model.preparation
        switch state.next {
        case .start, .restore, .selectFiles, .addVideo:
            if model.stage == .sources { Button("Fájlok hozzáadása…"){model.choose()} }
            else { Button("Felvételek kiválasztása"){model.stage = .sources} }
        case .needAudio:
            Button("Hangos videó hozzáadása…"){model.stage = .sources;model.choose()}
        case .oneAudible:
            if let only=model.project?.assets.first(where:{$0.audible}) {
                Button("Előzetes csak a hangos videóból"){model.draftChosen(only)}.help(only.name)
            }
        case .process:
            Button(model.canResumeDraft ? "Feldolgozás folytatása" : state.videos==0 || state.revision ? "Blokkok beolvasása" : "Feldolgozás indítása"){
                model.processImported()
            }.accessibilityIdentifier("process-imported")
        case .chooseCamera:
            if model.stage != .processing {
                Button("Kép és hang kiválasztása"){model.stage = .processing}
            } else if model.validPair {
                if let p=model.project, let ab=p.audioAB,ab.analysis==p.analysis?.path,ab.picture==model.pictureChoice,ab.audio==model.audioChoice {
                    Button("Felirat és előzetes készítése"){model.draftSynced()}.disabled(!model.syncConfirmed || !model.syncFramesReady)
                } else {
                    Button("Hangminták készítése"){model.prepareAB()}
                }
            } else if model.pictureChoice == model.audioChoice,let same=model.project?.assets.first(where:{$0.role=="video" && $0.id==model.pictureChoice}) {
                Button("Felirat és előzetes egy kamerából"){model.draftChosen(same)}.help(same.name)
            } else if let a=model.audition,model.pictureChoice.isEmpty && model.audioChoice.isEmpty {
                Button("Csak ez a fájl · előzetes"){model.draftChosen()}.help(a.name)
            } else {
                Button("Vissza a felvételekhez"){model.stage = .sources}
            }
        case .retryPhotos:
            Button("Olvasás újra"){model.scanReceipts(resume:true)}
        case .verifyPrices:
            Button("Árak ellenőrzése"){model.reviewingReceipts=true}
        case .preview:
            Button("Előzetes megtekintése"){model.stage = .review}
        case .running:
            if model.stage == .sources { Button("Folyamat megtekintése"){model.stage = .processing} }
            else { ProgressView().controlSize(.small) }
        }
    }
}

// Keep common actions accessible without scrolling past a full-height player.
struct ReviewActions: View {
    @ObservedObject var model: StudioModel
    let revision:Revision
    var body: some View {
        let pauses=revision.plan?.pauses ?? []
        let state=model.preparation
        if !pauses.isEmpty {
            Menu("Szünetek · \(pauses.count)") {
                ForEach(pauses) { gap in
                    let label=String(format:"%d:%02d · %.1f mp",gap.startMs/60000,(gap.startMs/1000)%60,Double(gap.endMs-gap.startMs)/1000)
                    Button(label.replacingOccurrences(of:".",with:",")) {
                        guard model.activeRevision==revision else{return}
                        model.requestCut(start:gap.startMs,end:gap.endMs)
                    }
                }
            }.fixedSize().disabled(model.isWorking)
             .help("Nézd meg a javasolt szünetet. Kivágás csak jóváhagyás után történik.")
        }
        if state.photos>0 {
            if state.readable == state.photos && state.products == 0 {
                Button("Árak ellenőrzése…") {model.player.pause();model.reviewingReceipts=true}
                    .disabled(model.isWorking).accessibilityIdentifier("review-receipts")
            } else {
            Menu(state.readable<state.photos ? "Blokkok · \(state.readable)/\(state.photos)" : "Árak · \(state.products)") {
                if state.readable<state.photos {
                    Button("Kimaradt képek beolvasása") {model.player.pause();model.scanReceipts(resume:true)}
                }
                if state.readable>0 {
                    Button("Árak ellenőrzése…") {model.player.pause();model.reviewingReceipts=true}
                }
                if state.products>0 {
                    Button("Termékek keresése a beszédben") {model.player.pause();model.preparePriceSuggestions()}
                    if let matches=model.currentPriceSuggestions?.items,!matches.isEmpty {
                        Divider()
                        ForEach(matches) { item in
                            Button(String(format:"%d:%02d  ",item.startMs/60000,(item.startMs/1000)%60)+String(item.caption.prefix(60))) {
                                model.openPriceSuggestion(item)
                            }
                        }
                    }
                    Button("Árkártya ennél a jelenetnél…") {
                        model.player.pause();model.chosenPriceSuggestion=nil;model.linkingPrice=true
                    }.disabled(model.duration<5)
                }
            }.fixedSize().disabled(model.isWorking)
             .help("A blokkfotók és az ellenőrzött termékek kezelése")
            }
        }
    }
}

extension CameraSync {
    func matches(_ a:String,_ b:String)->Bool{
        a != b && ((first==a && second==b) || (first==b && second==a))
    }
    func usable(in assets:[Asset])->Bool{
        guard first != second, strongCorrelation==true,let residual=maxResidualSeconds,
              residual>=0,residual<1/60,let samples=points,samples.count==3,
              samples.allSatisfy({$0.count==3 && $0.allSatisfy({$0.isFinite}) && $0[2]>0.35 && $0[2]<=1}),
              let delta=drift,(0.995...1.005).contains(1+delta),let offset=offsetSeconds,offset.isFinite,
              let a=assets.first(where:{$0.id==first && $0.audible}),
              let b=assets.first(where:{$0.id==second && $0.audible}) else{return false}
        let common=min(a.duration,b.duration*(1+delta)+offset)-max(0,offset)
        return common>=6 && common/(1+delta)>=6
    }
}
