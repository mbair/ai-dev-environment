import SwiftUI
import CryptoKit
import Combine
import AVKit
import AppKit
import Darwin

// Approved original Studio palette (Desktop.swift). Keep the light brand
// appearance independent of the macOS system's dark-mode preference.
enum StudioPalette {
 static let rose = Color(red:0.63,green:0.21,blue:0.32)
 static let cream = Color(red:0.975,green:0.96,blue:0.95)
 // Large surfaces are deliberately warm rather than pure white.
 static let canvas = Color(red:0.937,green:0.902,blue:0.886) // #EFE6E2
 static let paper = cream
 static let secondarySurface = Color(red:0.949,green:0.898,blue:0.902) // #F2E5E6
 static let outline = rose.opacity(0.13)
 static let quietRose = rose.opacity(0.13)
}
private let accent = StudioPalette.rose
private let fm = FileManager.default
private let config = Bundle.main.url(forResource:"StudioConfig",withExtension:"plist").flatMap{ NSDictionary(contentsOf:$0) as? [String:String] } ?? [:]
#if STUDIO_SOURCE_TEST
private let root = URL(fileURLWithPath:FileManager.default.currentDirectoryPath)
#else
private let root = URL(fileURLWithPath:config["root"] ?? "/nonexistent",isDirectory:true)
#endif
#if STUDIO_SOURCE_TEST
// This entry point has no application window or user project directory.
private let base = SourceWorkflowTest.sandbox.appendingPathComponent("projects")
private let reference = SourceWorkflowTest.sandbox.appendingPathComponent("fixtures")
#else
private let base = URL(fileURLWithPath:config["projects"] ?? "/nonexistent",isDirectory:true)
private let reference = root.appendingPathComponent("Videok",isDirectory:true)
#endif
private func exists(_ u:URL)->Bool { fm.fileExists(atPath:u.path) }
private func size(_ n:Int64)->String { ByteCountFormatter.string(fromByteCount:n,countStyle:.file) }
private func time(_ seconds:Double)->String { let n = max(0,Int(seconds.isFinite ? seconds : 0)); return String(format:"%d:%02d",n/60,n%60) }
private func fileLockHeld(_ path:URL)->Bool{
 let fd=Darwin.open(path.path,O_RDONLY | O_NOFOLLOW)
 guard fd>=0 else{return errno != ENOENT}
 defer{Darwin.close(fd)}
 if flock(fd,LOCK_SH | LOCK_NB)==0{_ = flock(fd,LOCK_UN);return false}
 return true // Cannot prove an exclusive worker is absent; fail closed.
}
private func dispatchLockHeld(_ b:URL)->Bool{fileLockHeld(b.appendingPathComponent(".studio-worker.lock"))}
private func projectLockHeld(_ p:URL)->Bool{fileLockHeld(p.appendingPathComponent(".lock"))}
private func read(_ u:URL)->String { (try? String(contentsOf:u,encoding:.utf8)) ?? "" }
struct CaptionLine:Identifiable,Equatable{
 let id:Int;let start:Double;let end:Double;let text:String
 static func parse(_ raw:String)->[CaptionLine]{
  func seconds(_ t:String)->Double?{
   let fields=t.trimmingCharacters(in:.whitespaces).replacingOccurrences(of:",",with:".").split(separator:":")
   guard fields.count==3,let h=Double(fields[0]),let m=Double(fields[1]),let s=Double(fields[2]),h.isFinite,m.isFinite,s.isFinite else{return nil}
   return h*3600+m*60+s
  }
  return raw.replacingOccurrences(of:"\r\n",with:"\n").components(separatedBy:"\n\n").enumerated().compactMap{(n,block) in
   let lines=block.split(separator:"\n",omittingEmptySubsequences:true)
   guard lines.count>=3 else{return nil}
   let bounds=lines[1].components(separatedBy:"-->")
   guard bounds.count==2,let a=seconds(bounds[0]),let b=seconds(bounds[1]),a>=0,b>a else{return nil}
   return CaptionLine(id:n,start:a,end:b,text:lines.dropFirst(2).joined(separator:" "))
  }
 }
}
struct SourceGroup:Decodable,Equatable {let ids:[String];let names:[String];let durationSeconds:Double;let gapSeconds:[Double];let requiresReview:Bool}
struct MediaTrack:Decodable,Equatable {let codec_type:String?}
struct Asset:Decodable,Identifiable,Equatable {
 let media:[MediaTrack]?
 var audible:Bool {verified && role=="video" && media?.contains(where:{$0.codec_type=="audio"})==true}
 let captureDate:String?; let id:String; let name:String;let path:String;let role:String;let device:String;let size:Int64;let duration:Double;let verified:Bool }
struct JobOutput:Decodable,Equatable {let path:String;let sha256:String}
struct ASRCheckpoint:Decodable,Equatable {let reused:Bool;let seconds:Double}
struct PreviewCheckpoint:Decodable,Equatable {let sections:Int;let cachedSections:Int}
struct StorageBudget:Decodable,Equatable {let copyBytes:Int64;let workingBytes:Int64;let requiredBytes:Int64;let availableBytes:Int64;let uniqueNew:Int}
struct Job:Decodable,Identifiable,Equatable {let selectionHash:String?;let importedInputs:[String:String]?;let exportSchema:Int?;let exportRevision:Int?;let exportFingerprint:String?;let storageBudget:StorageBudget?;let asrCheckpoint:ASRCheckpoint?;let previewCheckpoint:PreviewCheckpoint?;let outputs:[JobOutput]?;let id:String;let kind:String;let status:String;let detail:String;let done:Int;let total:Int}
struct Artifact:Decodable,Equatable {let kind:String;let path:String;let verified:Bool}
struct PauseCandidate:Decodable,Equatable,Identifiable {
 let startMs:Int
 let endMs:Int
 var id:Int {startMs}
}
struct EditPlan:Decodable,Equatable {let pauses:[PauseCandidate]?;let asset:String;let spans:[[Int]]}
struct Revision:Decodable,Identifiable,Equatable {let inputHash:String?;let plan:EditPlan?;let id:Int;let artifacts:[Artifact];let duration:Double;let renderSeconds:Double;let contentApproved:Bool;let canonicalFPS:Int?}
struct PictureEvidence:Decodable,Equatable {let first:String;let second:String;let suggestedPicture:String?}
struct CameraSync:Decodable,Equatable {let first:String;let second:String;let strongCorrelation:Bool?;let offsetSeconds:Double?;let drift:Double?;let maxResidualSeconds:Double?;let points:[[Double]]?}
struct CameraSyncReport:Decodable {let sync:[CameraSync]}
struct CoverageInterval:Decodable,Equatable {let asset:String;let startMs:Int;let endMs:Int;let residualMs:Double}
struct GroupCoverage:Decodable,Equatable {let reference:String;let group:[String];let intervals:[CoverageInterval];let missing:[String];let gapMilliseconds:[Int];let ordered:Bool;let allStrong:Bool;let withinOneFrame:Bool}
struct AnalysisSummary:Decodable,Equatable {let groupCoverage:[GroupCoverage]?;let path:String;let strongPairs:Int;let pairs:Int;let pictureEvidence:[PictureEvidence]?;let pictureWarnings:Int?}
struct ABStats:Decodable,Equatable {let peakDB:Double;let rmsDB:Double;let clippedFraction:Double;let sha256:String}
struct AudioAB:Decodable,Equatable {let analysis:String?;let picture:String;let audio:String;let paths:[String];let stats:[ABStats];let ratio:Double;let offset:Double}
struct TrialExport:Decodable,Equatable {let exportSchema:Int?;let revision:Int;let video:String;let subtitle:String;let seconds:Double;let technicalOnly:Bool}
struct PrerollSuggestion:Decodable,Equatable {let endMs:Int;let greeting:String;let evidence:[String]}
struct BrandProposal:Decodable,Equatable {let revision:Int;let key:String;let warnings:[String];let priceCount:Int;let ctaCount:Int;let hookSeconds:Double;let technicalOnly:Bool;let stale:Bool?;let preroll:PrerollSuggestion?}
struct PlaybackReview:Identifiable {let id=UUID();let title:String;let video:URL;let captions:[CaptionLine]}
struct AudioAudit:Decodable,Equatable {let lufs:Double;let truePeakDBTP:Double;let rangeLU:Double;let passed:Bool}
struct BrandMaster:Decodable,Equatable {let exportSchema:Int?;let audioAudit:AudioAudit?;let videoHash:String?;let subtitleHash:String?;let revision:Int;let key:String;let video:String;let subtitle:String;let seconds:Double;let technicalOnly:Bool;let alphaAuditPassed:Bool?;let reviewVideoHash:String?}
struct BrandReview:Decodable,Equatable {let audioAudit:AudioAudit?;let revision:Int;let key:String;let video:String;let subtitle:String;let seconds:Double;let technicalOnly:Bool;let alphaAuditPassed:Bool?;let videoHash:String?}
struct Project:Decodable,Identifiable,Equatable {let schema:Int;let id:String;let title:String;let assets:[Asset];let sourceGroups:[SourceGroup]?;let jobs:[Job];let revisions:[Revision];let activeRevision:Int?;let receiptScan:ReceiptScanLink?;let receiptRows:[ReceiptRow]?;let packages:[LocalPackage]?;let priceEvents:[PriceEvent]?;let priceSuggestions:[PriceSuggestions]?;let deliverySimulations:[MockDelivery]?;let analysis:AnalysisSummary?;let audioAB:AudioAB?;let trialExports:[TrialExport]?;let brandProposals:[BrandProposal]?;let brandReviews:[BrandReview]?;let brandMasters:[BrandMaster]?}
struct LegacyCut:Identifiable,Hashable {let id:Int;let url:URL;let project:URL
 var subtitle:URL {url.deletingPathExtension().appendingPathExtension("hu.srt")}
 var final:URL {project.appendingPathComponent("Final-v\(id)/Haul-v\(id)-4K60.mp4")}
 var finalSrt:URL {final.deletingPathExtension().appendingPathExtension("hu.srt")}
 var thumbnail:URL {project.appendingPathComponent("YouTube/Szimi-Haul-v\(id)-indexkep.jpg")}
 var metadataStore:MetadataStore {MetadataStore(project:project,version:id)}
}
enum Stage:Int,CaseIterable {case sources, processing, review, details, publish
 var title:String {["Felvételek","Feldolgozás","Előzetes","YouTube-adatlap","Közzététel"][rawValue]}
 var icon:String {["video","waveform","play.rectangle","photo.on.rectangle","paperplane"][rawValue]}
}
@MainActor final class StudioModel:ObservableObject {
 @Published var projects:[Project]=[]
 @Published var selected:String?
 @Published var legacyURL:URL?
 @Published var cuts:[LegacyCut]=[]
 @Published var cut:LegacyCut?
 @Published var stage:Stage = .sources { didSet { if started && oldValue != stage{persistSelection()} } }
 @Published var busy=false
 @Published private var previousSubmissionJobID:String?
 var awaitingJobStart:Bool {busy && currentJob?.id==previousSubmissionJobID}
 @Published var workerBusy=false
 @Published var error=""
 @Published var newTitle=""
 @Published var managing=false
 @Published var creating=false
 @Published var deviceSession:DeviceSession?
 @Published var reviewingReceipts=false
 @Published var showHelp=false
 @Published var editingPackage=false
 @Published var metadataEdit:MetadataRequest?
 func editMetadata(_ fullText:Bool){
  guard let cut,let haul,haul.cut==cut,let snapshot=haul.sheet else{return}
  metadataEdit=MetadataRequest(cut:cut,duration:haul.seconds>0 ? haul.seconds:nil,snapshot:snapshot,fullText:fullText || preferences.fullTextEditor)
 }
 func metadataSaved(_ request:MetadataRequest){
  metadataEdit=nil
  // Invalidate immediately instead of waiting for the two-second file refresh.
  guard cut==request.cut else{return}
  haul=nil
  refresh()
 }
 @Published var linkingPrice=false
 @Published var chosenPriceSuggestion:PriceSuggestion?
 struct CameraRequest:Identifiable {
  let id=UUID()
  let project:Project
  let revision:Revision
  let plan:EditPlan
  let line:CaptionLine
  let pairs:[CameraSync]
 }
 @Published var cameraRequest:CameraRequest?
 private var refreshOrder=RefreshOrder()
 @Published var reelSource:ReelSource?
 @Published var showSettings=false
 @Published private(set) var preferences=StudioPreferences()
 @Published private(set) var preferencesIssue=""
 @Published var captionsVisible=true
 @Published var importFilter="all"
 @Published private(set) var scanningFiles=false
 @Published var scanMessage=""
 private var scanTask:Task<Void,Never>?
 private let preferenceStore=StudioPreferencesStore(directory:base.deletingLastPathComponent())
 func openSettings(){
  guard started, !showSettings, !creating, deviceSession==nil, !reviewingReceipts, !editingPackage, metadataEdit==nil,
        !linkingPrice, chosenPriceSuggestion==nil, cameraRequest==nil, playbackReview==nil, !correctingCaption,
        NSApp.keyWindow?.sheetParent==nil, NSApp.keyWindow?.attachedSheet==nil else{return}
  player.pause()
  auditionPlayer.pause()
  showHelp=false
  showSettings=true
 }
 func applyPreferences(_ value:StudioPreferences,expected:StudioPreferences) async throws {
  let store=preferenceStore
  try await Task.detached(priority:.userInitiated){try store.save(value,expected:expected)}.value
  if value.showCaptions != preferences.showCaptions { captionsVisible=value.showCaptions }
  if value.importKind != preferences.importKind { importFilter=value.importKind }
  if value.volume != preferences.volume { player.volume=Float(value.volume) }
  if value.playbackRate != preferences.playbackRate { player.defaultRate=Float(value.playbackRate) }
  preferences=value
  preferencesIssue=""
 }
 @Published var trialApproval=false
 @Published var brandMasterApproval=false
 @Published var playbackReview:PlaybackReview?
 @Published var basket=SourceSelection()
 private var savedBaskets=[String:SourceSelection]()
 var sourceKey:String {legacyURL.map{SourceMaterial.localKey($0.path)} ?? selected ?? ""}
 var needsSourceCopy:Bool {
  legacyURL != nil || basket.changesExisting ||
   (!(project?.revisions.isEmpty ?? true) && basket.waiting.contains(where:\.isVideo))
 }
 private let draftStore=SourceDraftStore(directory:base.deletingLastPathComponent())
 @Published private(set) var sourceRecovery:SourceRecovery?
 func finishSourceRecovery(){
  guard let draft=sourceRecovery?.draft,draft.projectID==selected else{return}
  sourceRecovery=nil
  do {try draftStore.clear(draft.projectID)}
  catch {scanMessage="A folytatáshoz mentett listát nem sikerült lezárni. A médiafájlok megmaradtak."}
 }
 private func reconcileSources(_ project:Project){
  guard var recovery=sourceRecovery,project.id==recovery.draft.projectID else{return}
  let paths=recovery.reconcile(project)
  if !paths.isEmpty {
   var next=basket
   next.acknowledge(paths)
   if next != basket {basket=next}
  }
  if recovery.remaining.isEmpty {finishSourceRecovery()}
  else if sourceRecovery != recovery {sourceRecovery=recovery}
 }
 func recoverSelection() {
  guard let recovery=sourceRecovery,selected==recovery.draft.projectID,!isWorking,!scanningFiles else{return}
  scanningFiles=true
  scanMessage=""
  let scan=Task.detached(priority:.userInitiated){recovery.inspect()}
  scanTask=Task { [weak self] in
   let files=await withTaskCancellationHandler(operation:{await scan.value},onCancel:{scan.cancel()})
   guard !Task.isCancelled,let self else{return}
   self.scanningFiles=false
   self.scanTask=nil
   guard self.sourceRecovery==recovery,self.selected==recovery.draft.projectID,!self.isWorking else{return}
   guard files.count==recovery.remaining.count else{
    let found=Set(files.map(\.id))
    let absent=recovery.remaining.filter{!found.contains(SourceMaterial.localKey($0))}
    let sample=absent.prefix(2).map{($0 as NSString).lastPathComponent}.joined(separator:", ")
    self.scanMessage="Még \(absent.count) fájl hiányzik (\(sample)). Csatlakoztasd a forrást, majd próbáld újra."
    return
   }
   self.basket.add(files)
   self.error=""
   self.scanMessage="Kijelölés visszaállítva. Indítás előtt ellenőrizd a fájlokat."
  }
 }
 var selections:[URL] {basket.waiting.map(\.url)}
 func rememberSources(){
  if !sourceKey.isEmpty {savedBaskets[sourceKey]=basket.canReset ? basket:nil}
 }
 func restoreSources(){
  basket=savedBaskets[sourceKey] ?? SourceSelection()
  sourceRecovery=nil
  if let project {
   do {if let draft=try draftStore.load(project.id){sourceRecovery=SourceRecovery(draft)}}
   catch {scanMessage="A korábbi kijelölés nem olvasható. A Hozzáadás gombbal újra kiválaszthatod a fájlokat."}
   syncSources(project)
  }
 }
 func syncSources(_ p:Project) {
  guard selected==p.id,legacyURL==nil else{return}
  let folder=base.appendingPathComponent(p.id)
  let files=p.assets.compactMap { a -> SourceMaterial? in
   guard a.verified,["video","receiptCandidate"].contains(a.role),
         !a.path.hasPrefix("/"), !a.path.split(separator:"/").contains("..") else{return nil}
   return SourceMaterial(url:folder.appendingPathComponent(a.path),name:a.name,
      section:a.role=="video" ? (a.device=="Ismeretlen" ? "Videók":a.device):"Blokkfotók és képek",
      bytes:a.size,pending:false)
  }
  reconcileSources(p)
  showOriginals(files)
 }
 func showOriginals(_ files:[SourceMaterial]){
  var next=basket
  next.updateOriginals(files)
  if next != basket {basket=next}
 }
 @Published var haul:HaulProgress?
 @Published var finalReady=false
 @Published var showFinal=false
 @Published var subtitle=""
 @Published var lines:[CaptionLine]=[]
 @Published var selectedLine:CaptionLine?
 @Published var cutRequest:CutRequest?
 @Published var prerollConfirmation=false
 private var prerollRequest:(String,Int,String,Int)?
 @Published var correctingCaption=false
 @Published var correctedText=""
 @Published var playTime:Double=0
 @Published var duration:Double=0
 @Published var maps:[Int:Scenes]=[:]
 @Published var audition:Asset?
 @Published var pictureChoice=""
 @Published var audioChoice=""
 @Published var syncConfirmed=false
 @Published var syncFramesReady=false
 let auditionPlayer=AVPlayer()
 @Published private(set) var started=false
 @Published private(set) var startupIssue=false
 @Published private(set) var waitingForFolder=false
 @Published private(set) var folderMessage=""
 private var catalogTicket:Int?
 private var activeStartupReads=Set<Int>()
 private var folderPanel:NSOpenPanel?
 #if STUDIO_SOURCE_TEST
 var startupDelayForTest:Double=0
 #endif
 private struct Startup {
  var preferences=StudioPreferences()
  var issue=""
  var prior:[String:String]?
 }
 private var recoveryAttempted=Set<String>()
 private var playerObserver:Any?
 private var pendingSeek:NSKeyValueObservation?
 @Published private(set) var mediaToken=UUID()
 private var comparisonAnchor:(map:Scenes?,time:Double,rate:Float)?
 private var navigationID=UUID()
 @Published private(set) var shownURL:URL?
 @Published private(set) var legacyMarks:[ReviewMark]=[]
 var waveformTool:URL {root.appendingPathComponent(".local/bin/ffmpeg")}
 var reviewMarks:[ReviewMark] {
  if let cut {
   guard duration > 0 else {return []}
   var points=legacyMarks
   if let haul,haul.cut==cut,let sheet=haul.sheet,haul.metadataIssue==nil {
    points += ReviewMark.chapters(sheet.text,duration:duration)
   }
   return ReviewMark.checked(points,duration:duration)
  }
  guard let r=activeRevision,let project,let preview=r.artifacts.first(where:{$0.kind=="technicalPreview" && $0.verified}),
        shownURL==base.appendingPathComponent(project.id).appendingPathComponent(preview.path) else{return []}
  var points=ReviewMark.cuts(r.plan?.spans ?? [],duration:duration)
  // Branded packages have their own offset timeline. Do not mix the two.
  if let package=localPackage,package.brandKey==nil {
   points += ReviewMark.chapters("Draft\n"+package.chapters,duration:duration)
  }
  for price in project.priceEvents ?? [] where price.revision==r.id && price.verified {
   points.append(ReviewMark(kind:.pricePlan,seconds:Double(price.startMs)/1000,title:price.name))
  }
  return ReviewMark.checked(points,duration:duration)
 }
 private var shownSubtitle:URL?
 private var shownPlan:EditPlan?
 private var child:Process?
 let player=AVPlayer()
 var project:Project? {projects.first{$0.id==selected}}
 var packageNeedsBrandAlignment:Bool {currentBrandReview != nil && localPackage != nil && localPackage?.brandKey != currentBrandReview?.key}
 var localPackage:LocalPackage?{project?.packages?.last(where:{$0.revision==project?.activeRevision})}
 var activeRevision:Revision? {project?.revisions.first{$0.id==project?.activeRevision}}
 var currentBrandProposal:BrandProposal?{project?.brandProposals?.last(where:{$0.revision==project?.activeRevision && $0.stale != true})}
 var currentBrandReview:BrandReview?{project?.brandReviews?.last(where:{$0.revision==project?.activeRevision && $0.key==currentBrandProposal?.key && $0.alphaAuditPassed==true})}
 var currentPriceSuggestions:PriceSuggestions? {project?.priceSuggestions?.last(where:{$0.revision==project?.activeRevision && !$0.stale})}
 var currentSimulation:MockDelivery?{project?.deliverySimulations?.last(where:{$0.revision==project?.activeRevision && $0.simulationOnly && $0.archived != true})}
 var currentBrandMaster:BrandMaster?{project?.brandMasters?.last(where:{ExportRecovery.supports($0.exportSchema) && $0.revision==project?.activeRevision && $0.key==currentBrandProposal?.key && $0.technicalOnly && $0.alphaAuditPassed==true && currentBrandReview?.videoHash != nil && $0.reviewVideoHash==currentBrandReview?.videoHash})}
 var deliveryBinding:SimulationBinding?{
  guard let p=project,let r=activeRevision else{return nil}
  return SimulationBinding(project:p.id,revision:r.id,inputHash:r.inputHash,packageID:localPackage?.id,brandKey:currentBrandProposal?.key,masterVideoHash:currentBrandMaster?.videoHash,masterSubtitleHash:currentBrandMaster?.subtitleHash,reviewVideoHash:currentBrandMaster?.reviewVideoHash)
 }
 var simulationStale:Bool{guard let prior=currentSimulation else{return false};return prior.binding==nil || prior.binding != deliveryBinding}
 var savedTrial:TrialExport? {project?.trialExports?.last(where:{$0.revision==project?.activeRevision && $0.technicalOnly})}
 var currentTrial:TrialExport? {guard let savedTrial,ExportRecovery.supports(savedTrial.exportSchema) else{return nil};return savedTrial}
 var currentJob:Job? {project?.jobs.last}
 var resumableExport:Job? {
  guard let j=currentJob,ExportRecovery.supports(j.exportSchema),ExportRecovery.available(kind:j.kind,status:j.status,revision:j.exportRevision,active:activeRevision?.id,fingerprint:j.exportFingerprint) else{return nil}
  return j
 }
 var canResumeDraft:Bool {currentJob?.kind=="draft" && ["interrupted","failed"].contains(currentJob?.status ?? "") && activeRevision==nil && project?.assets.filter{$0.role=="video"}.count==1}
 var isWorking:Bool {busy || workerBusy || currentJob?.status=="running" || currentJob?.status=="queued"}
 @Published private(set) var legacyProjects:[URL]=[]
 nonisolated static func listLegacy()->[URL] {LegacyPreviews.folders(in:reference)}
 init(){
  playerObserver=player.addPeriodicTimeObserver(forInterval:CMTime(seconds:0.25,preferredTimescale:600),queue:.main){[weak self] t in
   Task{@MainActor in guard let self else{return};let now=self.player.currentTime().seconds;if now.isFinite{self.playTime=max(0,now)}}
  }
  refresh()
 }
 private lazy var monitor=StudioChangeMonitor { [weak self] in
  Task { @MainActor [weak self] in self?.refresh() }
 }
 private var lastRead=ProcessInfo.processInfo.systemUptime
 func refreshIfNeeded(){
  // Missing/unsupported watcher, in-place writes, external drives and sleep.
  let interval:Double=isWorking || scanningFiles ? 2 : 20
  if started && ProcessInfo.processInfo.systemUptime-lastRead >= interval { refresh() }
 }
 private func observeProject() {
  var paths=[base,reference]
  if let id=selected {paths.append(base.appendingPathComponent(id))}
  if let p=legacyURL {
   paths += [p,p.appendingPathComponent("04-Elozetes"),p.appendingPathComponent("YouTube")]
   if let cut {
    paths += [cut.final.deletingLastPathComponent(),cut.metadataStore.draft.deletingLastPathComponent(),
              ReviewMark.planURL(project:p,version:cut.id).deletingLastPathComponent()]
   }
  }
  monitor.follow(paths)
 }
 func offerFolderHelp(_ ticket:Int){
  guard !started,catalogTicket==ticket else{return}
  waitingForFolder=true
  if activeStartupReads.count>=2 {
   folderMessage="A Mac még nem válaszolt. Ellenőrizd az engedélykérést és a Fájlok és mappák beállítást."
  }
 }
 func chooseStudioFolder(){
  guard !started,waitingForFolder || startupIssue,folderPanel==nil,let window=NSApp.keyWindow else{return}
  let panel=NSOpenPanel()
  panel.canChooseFiles=false
  panel.canChooseDirectories=true
  panel.allowsMultipleSelection=false
  panel.canCreateDirectories=false
  panel.resolvesAliases=false
  panel.title="Meglévő stúdiómappa"
  panel.prompt="Megnyitás"
  panel.message="Válaszd a(z) „\(root.lastPathComponent)” mappát. A projektjeid a helyükön maradnak."
  panel.directoryURL=root.deletingLastPathComponent()
  folderPanel=panel
  panel.beginSheetModal(for:window) { [weak self,weak panel] response in
   guard let self else{return}
   self.folderPanel=nil
   guard response == .OK,let url=panel?.url else{return}
   self.resumeFolder(url)
  }
 }
 func resumeFolder(_ selected:URL) {
  guard !started,waitingForFolder || startupIssue else{return}
  guard selected.standardizedFileURL.path==root.standardizedFileURL.path else {
   folderMessage="Másik mappát választottál. A Studio ezt keresi – \(root.lastPathComponent)."
   return
  }
  guard activeStartupReads.count<2 else {
   folderMessage="A mappát kiválasztottad. Ha a Mac továbbra sem válaszol, indítsd újra a Studiót."
   return
  }
  // One explicit folder selection may re-open a stalled directory. The old
  // request cannot overwrite the result of the user's new choice.
  catalogTicket=nil
  refresh()
 }
 func refresh(){
  // The Documents access prompt may suspend open(2) for an unbounded
  // amount of time. Keep the first paint, Quit and window controls live.
  guard catalogTicket==nil else{return}
  if started { observeProject() }
  else {startupIssue=false;waitingForFolder=false;folderMessage=""}
  lastRead=ProcessInfo.processInfo.systemUptime
  let generation=refreshOrder.begin(), requestedMedia=mediaToken
  let b=base, target=selected, currentCut=cut, priorHaul=haul, opening = !started, folder=legacyURL
  if opening {
   catalogTicket=generation
   activeStartupReads.insert(generation)
   DispatchQueue.main.asyncAfter(deadline:.now()+8){ [weak self] in self?.offerFolderHelp(generation) }
  }
  let store=preferenceStore
  #if STUDIO_SOURCE_TEST
  let startupDelay=startupDelayForTest
  #endif
  Task.detached {
   #if STUDIO_SOURCE_TEST
   if opening,startupDelay>0 {try? await Task.sleep(nanoseconds:UInt64(startupDelay*1_000_000_000))}
   #endif
   var launch=Startup()
   let catalog=try? fm.contentsOfDirectory(at:b,includingPropertiesForKeys:[.isSymbolicLinkKey],options:.skipsHiddenFiles)
   if opening {
    if catalog != nil {
     do {launch.preferences=try store.load()}
     catch {launch.issue=error.localizedDescription}
     let file=b.appendingPathComponent("ui-session.json")
     launch.prior=(try? Data(contentsOf:file)).flatMap{try? JSONSerialization.jsonObject(with:$0) as? [String:String]}
    }
   }
   let rows=(catalog ?? []).compactMap{u -> Project? in
    guard (try? u.resourceValues(forKeys:[.isSymbolicLinkKey]).isSymbolicLink)==false,
          let data=try? Data(contentsOf:u.appendingPathComponent("state.json")),
          let p=try? JSONDecoder().decode(Project.self,from:data),p.schema==1,p.id==u.lastPathComponent else{return nil}
    return p
   }.sorted{$0.id>$1.id}
   let versions:[LegacyCut]=folder.map { p in LegacyPreviews.files(in:p).map{LegacyCut(id:$0.version,url:$0.url,project:p)} } ?? []
   let active=rows.first{$0.id==target}
   let pairs=Self.readPairs(active,in:b)
   return (rows,dispatchLockHeld(b),Self.readReceipts(active),pairs,Self.listLegacy(),await HaulProgress.read(currentCut,previous:priorHaul),opening ? LegacyPreviews.projects(in:reference):[],versions,launch,catalog != nil)
  }.valueOnMain { [weak self] result in
   let (rows,workerBusy,docs,pairs,legacy,snapshot,playable,versions,launch,readable)=result
   guard let self else{return}
   if opening {
    self.activeStartupReads.remove(generation)
    guard self.catalogTicket==generation else{return}
    self.catalogTicket=nil
    self.waitingForFolder=false
    self.folderMessage=""
    if let panel=self.folderPanel {panel.cancel(nil)}
   }
   guard self.refreshOrder.accept(generation) else{return}
   guard readable else {
    if !self.started {self.startupIssue=true}
    else {self.error="A projektmappa nem olvasható. A legutóbbi listát látod. Ellenőrizd a hozzáférést."}
    return
   }
   if let folder,self.legacyURL==folder,self.cut==currentCut,self.mediaToken==requestedMedia {
    if self.cuts != versions {self.cuts=versions}
    let showingFinal=self.showFinal
    let change=ReviewRefresh.action(selected:currentCut?.id,available:versions.map(\.id),
     showingFinal:showingFinal,validFinal:snapshot?.final==true,
     previous:self.haul?.playbackStamp(final:showingFinal),latest:snapshot?.playbackStamp(final:showingFinal))
    if self.haul != snapshot {self.haul=snapshot}
    if self.finalReady != (snapshot?.final==true) {self.finalReady=snapshot?.final==true}
    switch change {
    case .stay:break
    case .unavailable:
     self.stop();self.cut=nil;self.haul=nil;self.stage = .sources
     self.error="A kiválasztott előzetes már nem érhető el. Ellenőrizd a projekt fájljait."
     if let next=versions.first {self.select(next)}
    case .openLatest:
     if let next=versions.first {self.select(next)}
    case .reload,.fallbackToPreview:
     if let currentCut,let snapshot {self.select(currentCut,reloading:snapshot)}
     if change == .fallbackToPreview {self.error="A 4K videó már nem érhető el. Ugyanott az előzetest mutatom."}
    }
   }
   if self.selected==target && (self.pairOwner != target || self.cachedPairs != pairs) {
    self.pairOwner=target;self.cachedPairs=pairs
    if !self.validPair{self.syncConfirmed=false;self.syncFramesReady=false}
   }
   if self.selected==target {if self.receiptOwner != target || self.receiptDocs != docs {self.receiptOwner=target;self.receiptDocs=docs}}
   if self.legacyProjects != legacy {self.legacyProjects=legacy}
   let previousJob=self.currentJob
   let previousRevision=self.activeRevision?.id
   let previousProject=self.project?.id
   if self.projects != rows {self.projects=rows;if let p=self.project{self.syncSources(p)}}
   if let previousJob,["failed","interrupted","running","queued"].contains(previousJob.status),let job=self.currentJob,job.kind==previousJob.kind,job.status=="succeeded"{self.error=""}
   if self.workerBusy != workerBusy {self.workerBusy=workerBusy}
   if !self.started{
    self.preferences=launch.preferences
    self.preferencesIssue=launch.issue
    self.captionsVisible=launch.preferences.showCaptions
    self.importFilter=launch.preferences.importKind
    self.player.defaultRate=Float(launch.preferences.playbackRate)
    self.player.volume=Float(launch.preferences.volume)
    self.started=true
    self.observeProject()
    let prior=launch.prior
    let opening=self.preferences.openingProject(previous:prior ?? [:],projects:rows.map(\.id),legacy:playable.map(\.lastPathComponent))
    if let id=opening.project{self.openProject(id)}
    else if let name=opening.legacy,let p=self.legacyProjects.first(where:{$0.lastPathComponent==name}){self.openLegacy(p)}
    if !self.isWorking,self.resumableExport==nil{
     if self.preferences.start=="sources"{self.stage = .sources}
     else if self.preferences.start=="resume",let id=self.selected,prior?["project"]==id,
             let raw=prior?["stage"],let n=Int(raw),let stage=Stage(rawValue:n){self.stage=stage}
    }
   }
   if self.legacyURL==nil,let p=self.project,let j=self.currentJob,["running","queued"].contains(j.status),!self.busy,!self.workerBusy,!dispatchLockHeld(b),!projectLockHeld(b.appendingPathComponent(p.id)) {
    let key=p.id+":"+j.id
    if self.recoveryAttempted.insert(key).inserted {self.recover()}
   }
   if self.legacyURL==nil, let r=self.activeRevision, let p=self.project,
      let a=r.artifacts.first(where:{$0.kind=="technicalPreview" && $0.verified}){
    let u=base.appendingPathComponent(p.id).appendingPathComponent(a.path)
    if self.shownURL != u {
     let previously=self.shownPlan, seconds=self.player.currentTime().seconds, rate=self.player.rate
     self.install(u);self.duration=r.duration
     if let old=previously,let next=r.plan,old.asset==next.asset,seconds.isFinite{
      let (position,exact)=Self.mapPosition(seconds,from:old,to:next)
      let token=self.mediaToken
      Task{await self.player.seek(to:CMTime(seconds:min(max(0,position),max(0,r.duration-0.05)),preferredTimescale:600),toleranceBefore:.zero,toleranceAfter:.zero);if token==self.mediaToken && rate>0 && self.stage == .review && !self.showSettings{self.player.play()}}
      if !exact{self.error="A jelenet eredeti előfordulása nincs ebben a változatban; a legközelebbi megtartott részhez ugrottam."}
     }
    }
    self.shownPlan=r.plan
    if let sub=r.artifacts.first(where:{$0.kind=="draftSubtitle"}) {
     let path=base.appendingPathComponent(p.id).appendingPathComponent(sub.path)
     if self.shownSubtitle != path {self.shownSubtitle=path;self.setSubtitle(read(path))}
     // Rapid automatic price matching can land in the same refresh as the finished draft.
     let completedDraft = self.currentJob?.kind=="price-suggest" && previousRevision != r.id
       ? p.jobs.dropLast().last : self.currentJob
     if self.preferences.autoOpenReview, DraftNavigation.shouldOpen(processing:self.stage == .processing,kind:completedDraft?.kind,
       status:completedDraft?.status,changed:previousProject==p.id && (previousJob?.id != completedDraft?.id || previousJob?.status != "succeeded"),
       ready:sub.verified && exists(u) && exists(path) && !self.lines.isEmpty) {
      self.stage = .review
     }
    }
   }
  }
 }
 private let sessionWriter=DispatchQueue(label:"hu.beautybyszimi.studio.session")
 private func persistSelection(){
  var data=["stage":String(stage.rawValue)]
  if let id=selected{data["project"]=id}
  if let legacyURL{data["legacy"]=legacyURL.lastPathComponent}
  let destination=base.appendingPathComponent("ui-session.json")
  if let raw=try? JSONSerialization.data(withJSONObject:data){
   sessionWriter.async{try? raw.write(to:destination,options:.atomic)}
  }
 }
 func newProject(){
  let title=newTitle.trimmingCharacters(in:.whitespacesAndNewlines)
  guard !title.isEmpty else{return}
  launch(["create",title]){[weak self] data in
   guard let self,let p=try? JSONDecoder().decode(Project.self,from:data) else{return}
   if !self.projects.contains(where:{$0.id==p.id}){self.projects.insert(p,at:0)}
   self.openProject(p.id);self.newTitle=""
  }
 }
 func openProject(_ id:String){
  guard !busy else{return};rememberSources();stop();legacyURL=nil;cut=nil;haul=nil;selected=id;restoreSources();error="";stage = .sources;refresh()
  if isWorking || resumableExport != nil {stage = .processing}
  else if project?.activeRevision != nil {stage = .review}
  persistSelection()
 }
 static func mapPosition(_ seconds:Double,from old:EditPlan,to new:EditPlan)->(Double,Bool){
  guard old.asset==new.asset else{return (0,false)}
  return SourceTimeline.map(seconds,from:old.spans,to:new.spans)
 }
 func stop(){scanTask?.cancel();scanTask=nil;scanningFiles=false;scanMessage="";importFilter=preferences.importKind;captionsVisible=preferences.showCaptions;pictureChoice="";audioChoice="";syncConfirmed=false;syncFramesReady=false;shownSubtitle=nil;shownPlan=nil;auditionPlayer.pause();auditionPlayer.replaceCurrentItem(with:nil);audition=nil;player.pause();player.replaceCurrentItem(with:nil);shownURL=nil;comparisonAnchor=nil;legacyMarks=[];setSubtitle("");duration=0;playTime=0;showFinal=false;finalReady=false;mediaToken=UUID();pendingSeek=nil}
 func choose(){
  let owner=sourceKey
  guard !owner.isEmpty,!scanningFiles,!isWorking else{return}
  let panel=NSOpenPanel()
  panel.canChooseDirectories=true
  panel.allowsMultipleSelection=true
  panel.resolvesAliases=false
  panel.prompt="Hozzáadás"
  panel.message="Válaszd ki a videókat, a blokkfotókat vagy a teljes mappát."
  guard panel.runModal() == .OK,sourceKey==owner else{return}
  addSources(panel.urls)
 }
 func addSources(_ urls:[URL],staged:Bool=false){
  let owner=sourceKey,kind=importFilter,recursive=preferences.includeSubfolders
  guard !owner.isEmpty,!scanningFiles,!isWorking else{return}
  scanningFiles=true
  scanMessage=""
  let scan=Task.detached(priority:.userInitiated){
   SourceMaterial.pendingItems(staged ? urls:MediaFilter.scan(urls,kind:kind,includeSubfolders:recursive))
  }
  scanTask=Task { [weak self] in
   let files=await withTaskCancellationHandler(operation:{await scan.value},onCancel:{scan.cancel()})
   guard !Task.isCancelled,let self,self.sourceKey==owner else{return}
   let count=self.basket.selected.count
   self.basket.add(files)
   self.scanningFiles=false
   self.scanTask=nil
   self.scanMessage=files.isEmpty ? "Nincs hozzáadható fájl. Ellenőrizd a szűrőt és az almappákat." :
    (count==self.basket.selected.count ? "Ezek a fájlok már szerepelnek a válogatásban.":"")
  }
 }
 func openUSB(){
  guard !isWorking,!scanningFiles else{return}
  if let id=selected {deviceSession=DeviceSession(projectID:id)}
  else if legacyURL != nil {startSelection(usb:true)}
 }
 // A different set of originals gets its own project. Legacy projects, old
 // approvals, edits, USB receipts and published packages are never rewritten.
 func startSelection(usb:Bool=false,prepare:Bool?=nil){
  guard needsSourceCopy,!scanningFiles,!isWorking,usb || basket.videoCount>0 else{return}
  let owner=sourceKey,chosen=basket.selected,old=selected.map{base.appendingPathComponent($0)}
  let title=project?.title ?? ((legacyURL?.lastPathComponent ?? "")+" · Haul")
  launch(["create",String(title.prefix(86))+" · új vágás"]){[weak self] data in
   guard let self, self.sourceKey==owner else{return}
   guard let next=try? JSONDecoder().decode(Project.self,from:data) else{
    self.error="Az új projektet nem sikerült megnyitni. A válogatás megmaradt.";return
   }
   let dest=base.appendingPathComponent(next.id)
   self.busy=true
   Task {
    do{
     let pending=try await Task.detached(priority:.userInitiated){
      let inputs=chosen.map(\.url)
      let urls=try old.map{try USBStaging.carry(inputs,from:$0,to:dest)} ?? inputs
      return zip(chosen,urls).map {item,u in
       SourceMaterial(url:u,name:item.name,section:item.isVideo ? "Új videók":"Új képek",bytes:item.bytes,pending:true)
      }
     }.value
     self.busy=false
     guard self.sourceKey==owner else{return}
     if !self.projects.contains(where:{$0.id==next.id}) {self.projects.insert(next,at:0)}
     // Keep the parent's choices available, including if USB browsing is cancelled.
     self.openProject(next.id)
     self.basket.add(pending)
     // A directory notification can still carry the busy bit of the create
     // job that just exited. Check the real lock before chaining the import.
     self.workerBusy=dispatchLockHeld(base)
     guard !self.isWorking else{
      self.scanMessage="A kijelölés megmaradt. Amint a háttérfeladat véget ér, indíthatod az importálást."
      return
     }
     if usb {self.openUSB()}else{self.importSelected(prepare:prepare)}
    }catch{
     self.busy=false
     self.error="Az USB-másolat ellenőrzése nem sikerült. A válogatásod megmaradt. Ellenőrizd a fájlt vagy válaszd ki újra."
    }
   }
  }
 }
 func setSubtitle(_ value:String){subtitle=value;lines=CaptionLine.parse(value);selectedLine=nil}
 func previewPreroll(){guard let x=currentBrandProposal?.preroll else{return};seek(Double(x.endMs)/1000)}
 func requestPreroll(){guard let p=project,let rev=activeRevision,let proposal=currentBrandProposal,let suggestion=proposal.preroll else{return};player.pause();prerollRequest=(p.id,rev.id,proposal.key,suggestion.endMs);prerollConfirmation=true}
 func applyPreroll(){guard let request=prerollRequest,project?.id==request.0,activeRevision?.id==request.1,currentBrandProposal?.key==request.2,currentBrandProposal?.preroll?.endMs==request.3 else{error="Megváltozott a kijelölt változat; ellenőrizd újra a javaslatot.";return};stage = .processing;launch(["edit",request.0,String(request.1),"0",String(request.3)]){_ in}}
 func requestCut(start:Int?=nil,end:Int?=nil){
  guard !isWorking,legacyURL==nil,let p=project,let rev=activeRevision,let spans=rev.plan?.spans,
        let bound=CutImpact(spans:spans,start:0,end:1)?.total, bound>1000,
        let preview=rev.artifacts.first(where:{$0.kind=="technicalPreview" && $0.verified}),
        let movie=shownURL,movie==base.appendingPathComponent(p.id).appendingPathComponent(preview.path),
        movie.resolvingSymlinksInPath().path.hasPrefix(base.appendingPathComponent(p.id).resolvingSymlinksInPath().path+"/"),
        exists(movie),playTime.isFinite else{
   error="Ehhez a vágáshoz ellenőrzött helyi előzetesre és legalább egy másodpercnyi megtartott részre van szükség.";return
  }
  let position=Int(min(Double(bound),max(0,playTime*1000)))
  let length=min(2000,bound-1000)
  let lower=start ?? min(position,bound-min(500,length))
  let upper=min(end ?? (lower+length),bound)
  guard lower>=0,lower<upper else{error="A kijelölt rész kívül esik az előzetesen.";return}
  player.pause()
  cutRequest=CutRequest(project:p.id,revision:rev,media:mediaToken,movie:movie,spans:spans,
    selection:lower..<upper,prices:(p.priceEvents ?? []).filter{$0.revision==rev.id},
    lines:lines,volume:Float(preferences.volume),total:bound)
 }
 func requestSentenceCut(_ line:CaptionLine) {
  guard selectedLine==line,line.start.isFinite,line.end.isFinite,line.start>=0,line.end<=86_400 else{return}
  requestCut(start:Int((line.start*1000).rounded()),end:Int((line.end*1000).rounded()))
 }
 func applyExclusion(_ request:CutRequest,_ start:Int,_ end:Int){
  guard cutRequest?.id==request.id else{return}
  cutRequest=nil
  guard !isWorking,legacyURL==nil,project?.id==request.project,activeRevision==request.revision,
        shownURL==request.movie,mediaToken==request.media,lines==request.lines,
        (project?.priceEvents ?? []).filter({$0.revision==request.revision.id})==request.prices,
        CutImpact(spans:request.spans,start:start,end:end)?.canApply==true else{
   error="Időközben változott a projekt. Ellenőrizd a kijelölést újra. A videó változatlan.";return
  }
  stage = .processing
  launch(["edit",request.project,String(request.revision.id),String(start),String(end)]){_ in}
 }
 func cameraPairs()->[CameraSync]{pairOwner==selected ? cachedPairs:[]}
 private var pairOwner:String?
 @Published private var cachedPairs:[CameraSync]=[]
 nonisolated static func readPairs(_ p:Project?,in base:URL)->[CameraSync]{
  guard let p,let report=p.analysis,
        let job=p.jobs.last(where:{$0.kind=="analysis" && $0.status=="succeeded"}),
        let output=job.outputs?.first(where:{$0.path==report.path}) else{return []}
  let folder=base.appendingPathComponent(p.id).resolvingSymlinksInPath()
  let path=folder.appendingPathComponent(report.path).resolvingSymlinksInPath()
  guard path.path.hasPrefix(folder.path+"/"),let bytes=try? Data(contentsOf:path),
        SHA256.hash(data:bytes).map({String(format:"%02x",$0)}).joined()==output.sha256,
        let decoded=try? JSONDecoder().decode(CameraSyncReport.self,from:bytes) else{return []}
  return decoded.sync.filter{$0.usable(in:p.assets)}
 }
 var validPair:Bool {cameraPairs().contains{$0.matches(pictureChoice,audioChoice)}}
 func requestCamera(_ line:CaptionLine){
  guard !isWorking,let p=project,let r=activeRevision,let plan=r.plan,selectedLine==line else{
   error="A jelenet nem elérhető. Jelöld ki újra a mondatot.";return
  }
  let pairs=cameraPairs()
  guard pairs.contains(where:{$0.first==plan.asset || $0.second==plan.asset}) else{
   error="A szinkronadatok nem elérhetők. Ellenőrizd a kamerákat.";return
  }
  player.pause()
  cameraRequest=CameraRequest(project:p,revision:r,plan:plan,line:line,pairs:pairs)
 }
 func switchCamera(_ camera:String,_ request:CameraRequest){
  guard cameraRequest?.id==request.id else{return}
  cameraRequest=nil
  guard !isWorking,let p=project,p.id==request.project.id,let r=activeRevision,r==request.revision,
        selectedLine==request.line,p.analysis==request.project.analysis else{
   error="A projekt közben megváltozott vagy feldolgozás alatt áll. A kameraváltást nem mentettük. Jelöld ki újra a mondatot.";return
  }
  let line=request.line
  player.pause();stage = .processing
  launch(["picture-switch",p.id,String(r.id),camera,String(Int((line.start*1000).rounded())),String(Int((line.end*1000).rounded())),"confirmed"]){_ in}
 }
 func correctCaption(){
  guard let p=project,let rev=activeRevision,let line=selectedLine,lines.contains(line),!isWorking else{return}
  launch(["correct",p.id,String(rev.id),String(Int((line.start*1000).rounded())),String(Int((line.end*1000).rounded())),correctedText]){[weak self] _ in
   self?.correctingCaption=false
  }
 }
 func restore(_ rev:Int){guard let p=project else{return};launch(["restore",p.id,String(rev)]){_ in}}
 func importSelected(prepare requested:Bool?=nil){
  guard let p=project,!selections.isEmpty,!scanningFiles,!isWorking,!needsSourceCopy else{return}
  let record=SourceDraft(projectID:p.id,paths:selections.map(\.path),previousImportID:p.jobs.last(where:{$0.kind=="import"})?.id)
  do {try draftStore.save(record)}
  catch {
   // A bad reminder must not block importing files explicitly chosen by the user.
   scanMessage="A kijelölést most csak a Studio bezárásáig tudom megjegyezni. A fájlok átvételét külön ellenőrzöm."
  }
  sourceRecovery=SourceRecovery(record)
  stage = .processing
  let prepare=requested ?? preferences.autoPrepare
  launch([prepare ? "prepare":"import",p.id]+record.paths){[weak self] _ in
   guard let self, self.selected==p.id else{return}
   self.basket.imported()
   self.scanMessage=""
   self.finishSourceRecovery()
   if !prepare,self.stage == .processing{self.stage = .sources}
  }
 }
 func preparePriceSuggestions(){guard let p=project,let r=activeRevision else{return};launch(["price-suggest",p.id,String(r.id)]){_ in}}
 func openPriceSuggestion(_ proposal:PriceSuggestion){chosenPriceSuggestion=proposal;seek(Double(proposal.startMs)/1000);player.pause();linkingPrice=true}
 func linkPrice(_ row:String,_ start:Int,_ end:Int){
  guard let p=project,let r=activeRevision,!isWorking else{return}
  let regenerate=currentPriceSuggestions != nil
  launch(["price-link",p.id,String(r.id),row,String(start),String(end),"confirmed"]){[weak self] _ in
   guard let self,self.selected==p.id,self.activeRevision?.id==r.id else{return}
   self.linkingPrice=false
   self.chosenPriceSuggestion=nil
   if regenerate{self.preparePriceSuggestions()}
  }
 }
 func alignPackageBrand(){guard let p=project,let r=activeRevision else{return};launch(["package-align-brand",p.id,String(r.id)]){_ in}}
 func preparePackage(){guard let p=project,let r=activeRevision else{return};launch(["package-trial",p.id,String(r.id)]){[weak self] _ in self?.stage = .details}}
 func selectThumbFrame(_ slot:Int){guard let p=project,let r=activeRevision,playTime.isFinite else{return};player.pause();launch(["package-frame",p.id,String(r.id),String(Int((playTime*1000).rounded())),String(slot)]){_ in}}
 func prepareVisuals(){guard let p=project,let r=activeRevision else{return};launch(["package-visuals",p.id,String(r.id)]){_ in}}
 func savePackage(_ title:String,_ description:String,_ chapters:String,_ chosen:Int,expected:LocalPackage){
  guard let p=project,let r=activeRevision,localPackage?.id==expected.id,expected.revision==r.id else{
   error="A változat közben megváltozott. Másold ki a szerkesztett szöveget, majd nyisd meg újra.";return
  }
  launch(["package-save",p.id,String(r.id),title,description,chapters,String(chosen)]){[weak self] _ in
   self?.editingPackage=false
  }
 }
 func scanReceipts(resume:Bool=false){guard let p=project else{return};stage = .processing;launch(["receipt-scan",p.id]+(resume ? ["--resume"]:[])){_ in}}
 private var receiptOwner:String?
 @Published private var receiptDocs:[ReceiptReport]=[]
 func receiptReport()->[ReceiptReport]{receiptOwner==selected ? receiptDocs:[]}
 nonisolated static func readReceipts(_ project:Project?)->[ReceiptReport]{
  guard let p=project,let scan=p.receiptScan else{return []}
  let ids=p.assets.filter{$0.role=="receiptCandidate"}.map(\.id)
  let root=base.appendingPathComponent(p.id).resolvingSymlinksInPath()
  let file=root.appendingPathComponent(scan.path).resolvingSymlinksInPath()
  guard file.path.hasPrefix(root.path+"/"),let data=try? Data(contentsOf:file),
        SHA256.hash(data:data).map({String(format:"%02x",$0)}).joined()==scan.sha256,
        let reports=try? JSONDecoder().decode([ReceiptReport].self,from:data),
        reports.map(\.asset)==ids else{return []}
  return reports
 }
 @Published var savedReceiptToken=UUID()
 private var matchAfterClose=false
 func saveReceipt(_ asset:String,_ index:Int,_ name:String,_ store:String,_ paid:String,_ quantity:String,_ unit:String,_ kind:String,_ separate:Bool){
  guard let p=project,!isWorking else{return}
  launch(["receipt-record",p.id,asset,String(index),name,store,paid,quantity,unit,kind,separate ? "confirmed-separate":"confirmed"]){[weak self] _ in
   guard let self, self.selected==p.id else{return}
   self.matchAfterClose=true
   self.savedReceiptToken=UUID()
  }
 }
 func receiptReviewClosed(){
  guard matchAfterClose else{return}
  matchAfterClose=false
  guard let p=project,let r=activeRevision,!busy else{return}
  launch(["price-suggest",p.id,String(r.id)]){[weak self] _ in
   guard let self,self.selected==p.id,self.activeRevision?.id==r.id else{return}
   self.stage = .review
  }
 }
 func draft(){guard let p=project else{return};stage = .processing;launch(["draft",p.id]){_ in}}
 func listen(_ a:Asset){
  guard let p=project,!isWorking,a.audible,p.assets.contains(a) else{return}
  auditionPlayer.pause()
  audition=a
  auditionPlayer.replaceCurrentItem(with:AVPlayerItem(url:base.appendingPathComponent(p.id).appendingPathComponent(a.path)))
  auditionPlayer.play()
 }
 func prepareAB(){guard let p=project,validPair,!isWorking,!pictureChoice.isEmpty,!audioChoice.isEmpty,pictureChoice != audioChoice else{return};auditionPlayer.pause();syncConfirmed=false;launch(["audio-ab",p.id,pictureChoice,audioChoice]){_ in}}
 func playAB(_ index:Int){guard let p=project,let ab=p.audioAB,ab.paths.indices.contains(index) else{return};auditionPlayer.pause();auditionPlayer.replaceCurrentItem(with:AVPlayerItem(url:base.appendingPathComponent(p.id).appendingPathComponent(ab.paths[index])));auditionPlayer.play()}
 func draftSynced(){guard let p=project,validPair,!isWorking,let ab=p.audioAB,ab.analysis==p.analysis?.path,ab.picture==pictureChoice,ab.audio==audioChoice,syncConfirmed,syncFramesReady else{return};auditionPlayer.pause();stage = .processing;launch(["draft",p.id,"--source",pictureChoice,"--audio",audioChoice,"--sync-confirmation","confirmed"]){_ in}}
 func draftChosen(_ source:Asset?=nil){
  guard let p=project,let a=source ?? audition,p.assets.contains(a),a.audible,
        !isWorking,!basket.edited,sourceRecovery==nil,!preparation.importFailed else{return}
  auditionPlayer.pause()
  stage = .processing
  launch(["draft",p.id,"--source",a.id]){_ in}
 }

 func planBrand(){guard let p=project,let r=activeRevision else{return};launch(["brand-plan",p.id,String(r.id)]){_ in}}
 func rebuildTimeline(){guard let p=project,let r=activeRevision else{return};stage = .processing;launch(["rebuild-timeline",p.id,String(r.id)]){_ in}}
 func renderBrandReview(){guard let p=project,let r=activeRevision else{return};stage = .processing;launch(["brand-review",p.id,String(r.id)]){_ in}}
 func showReview(_ video:String,_ subtitle:String,_ title:String){
  guard let p=project else{return}
  let folder=base.appendingPathComponent(p.id).standardizedFileURL.resolvingSymlinksInPath()
  let file=folder.appendingPathComponent(video).standardizedFileURL.resolvingSymlinksInPath(), subs=folder.appendingPathComponent(subtitle).standardizedFileURL.resolvingSymlinksInPath()
  guard [file,subs].allSatisfy({$0.path.hasPrefix(folder.path+"/") && exists($0)}) else{error="Ehhez a változathoz hiányzik a videó vagy a magyar felirat.";return}
  player.pause();auditionPlayer.pause();playbackReview=PlaybackReview(title:title,video:file,captions:CaptionLine.parse(read(subs)))
 }
 func openBrandReview(){guard let result=currentBrandReview else{return};showReview(result.video,result.subtitle,"v\(result.revision) · Arculatos előzetes")}

 func brandTrial(){guard let p=project,let r=activeRevision else{return};stage = .processing;launch(["brand-trial",p.id,String(r.id)]){_ in}}
 func brandSample(){guard let p=project else{return};stage = .processing;launch(["brand-sample",p.id]){_ in}}
 func analyze(){guard let p=project else{return};stage = .processing;launch(["analyze",p.id]){_ in}}
 func approveExportTrial(){guard let p=project,let r=activeRevision else{return};stage = .processing;launch(["approve-and-export-trial",p.id,String(r.id),"confirmed"]){_ in}}
 func openSavedTrial(){guard let p=project,let trial=savedTrial else{return};let folder=base.appendingPathComponent(p.id).standardizedFileURL.resolvingSymlinksInPath();let file=folder.appendingPathComponent(trial.video).standardizedFileURL.resolvingSymlinksInPath();guard file.path.hasPrefix(folder.path+"/"),exists(file) else{error="A 4K-próba fájlja hiányzik.";return};NSWorkspace.shared.open(file)}
 func exportTrial(){guard let p=project,let r=activeRevision else{return};stage = .processing;launch(["export-trial",p.id,String(r.id)]){_ in}}
 func simulateDelivery(_ action:String,_ values:[String]){guard let p=project,let r=activeRevision else{return};launch(["delivery-simulation",p.id,String(r.id),action,"confirmed"]+values){_ in}}
 func openBrandMaster(){guard let result=currentBrandMaster else{return};showReview(result.video,result.subtitle,"v\(result.revision) · Arculatos 4K próba")}

 func renderBrandMaster(){guard let p=project,let r=activeRevision,currentTrial != nil,currentBrandReview != nil else{return};stage = .processing;launch(["brand-master-trial",p.id,String(r.id),"confirmed"]){_ in}}
 func benchmark(){guard let p=project else{return};stage = .processing;launch(["benchmark",p.id]){_ in}}
 func openTestOutput(){
  guard let p=project,let j=currentJob,j.status=="succeeded",["brand-sample","brand-trial","brand-review","brand-master-trial","export-trial","approved-export-trial","benchmark"].contains(j.kind),let f=j.outputs?.first(where:{$0.path.hasSuffix(".mp4")}) else{return}
  if j.kind=="brand-review"{openBrandReview();return}
  if j.kind=="brand-master-trial"{openBrandMaster();return}
  let folder=base.appendingPathComponent(p.id).standardizedFileURL.resolvingSymlinksInPath()
  let target=folder.appendingPathComponent(f.path).standardizedFileURL.resolvingSymlinksInPath()
  guard target.path.hasPrefix(folder.path+"/"),exists(target) else{error="A próbarender fájlja nem érhető el.";return}
  NSWorkspace.shared.open(target)
 }
 func recover(){
  guard let p=project, !busy,!dispatchLockHeld(base),!projectLockHeld(base.appendingPathComponent(p.id)) else{return}
  launch(["recover",p.id]){_ in}
 }
 func launch(_ args:[String],completion:@escaping(Data)->Void){
  guard !busy && !dispatchLockHeld(base) else{error="A háttérben már fut egy feladat. Nem indítok másodikat.";return};previousSubmissionJobID=currentJob?.id;busy=true;error=""
  let proc=Process()
  let logs=base.deletingLastPathComponent().appendingPathComponent("logs")
  do{try fm.createDirectory(at:logs,withIntermediateDirectories:true)}catch{busy=false;self.error=error.localizedDescription;return}
  let nonce=UUID().uuidString
  let out=logs.appendingPathComponent(nonce+".out"),err=logs.appendingPathComponent(nonce+".err")
  fm.createFile(atPath:out.path,contents:nil,attributes:[.posixPermissions:0o600])
  fm.createFile(atPath:err.path,contents:nil,attributes:[.posixPermissions:0o600])
  do{
   let stdout=try FileHandle(forWritingTo:out),stderr=try FileHandle(forWritingTo:err)
   proc.executableURL=URL(fileURLWithPath:"/usr/bin/caffeinate")
   proc.arguments=["-i",root.appendingPathComponent(".hang/bin/python").path,root.appendingPathComponent("Mac/Studio2/dispatch.py").path,"--base",base.path]+args
   proc.standardOutput=stdout;proc.standardError=stderr;proc.standardInput=FileHandle.nullDevice
   proc.terminationHandler={[weak self] p in
    try? stdout.close();try? stderr.close()
    let data=(try? Data(contentsOf:out)) ?? Data()
    let message=read(err)
    Task{@MainActor in
     guard let self else{return}
     self.busy=false;self.child=nil
     if p.terminationStatus==0 {completion(data)}
     else if args.first=="recover" && (p.terminationStatus==75 || message.contains("A projektet éppen egy másik munkás használja.")){
      if let project=self.project,let job=self.currentJob{self.recoveryAttempted.remove(project.id+":"+job.id)}
     }else {self.error=message.isEmpty ? "A feladat megszakadt.":String(message.suffix(900))}
     self.refresh()
    }
   }
   try proc.run();child=proc
  }catch{busy=false;self.error=error.localizedDescription}
 }

 func openLegacy(_ p:URL){
  guard !busy else{return};rememberSources();stop();selected=nil;legacyURL=p;restoreSources();stage = .review;error="";maps=[:]
  cuts=LegacyPreviews.files(in:p).map{LegacyCut(id:$0.version,url:$0.url,project:p)}
  if cuts.isEmpty { stage = .sources }
  cut=nil;haul=nil
  if cuts.isEmpty {refresh()}
  if let first=cuts.first{select(first)};persistSelection()
 }
 func select(_ new:LegacyCut){select(new,reloading:nil)}
 private func select(_ new:LegacyCut,reloading:HaulProgress?){
  if comparisonAnchor==nil,let old=cut {
   let seconds=player.currentTime().seconds
   comparisonAnchor=(maps[old.id],seconds.isFinite ? seconds:playTime,player.rate)
  }
  let anchor=comparisonAnchor
  navigationID=UUID()
  let action=navigationID
  finalReady=reloading?.final==true
  showFinal=showFinal && finalReady
  let movie=showFinal ? new.final:new.url, subtitleURL=showFinal ? new.finalSrt:new.subtitle
  haul=reloading;cut=new;legacyMarks=[];duration=0;playTime=0;setSubtitle("")
  install(movie)
  if reloading==nil {refresh()}
  let token=mediaToken
  Task {
   let asset=AVURLAsset(url:movie)
   let raw=(try? await asset.load(.duration).seconds) ?? 0
   let dur=raw.isFinite && raw>0 ? raw:0
   let (mapping,points,captions)=await Task.detached(priority:.userInitiated){
    let (scene,marks)=ReviewMark.legacy(project:new.project,version:new.id,duration:dur)
    return (scene,marks,read(subtitleURL))
   }.value
   guard token==mediaToken else{return}
   setSubtitle(captions)
   duration=dur
   legacyMarks=points
   maps[new.id]=mapping
   // HaulProgress checks final media once, on a background task.
   guard action==navigationID,let anchor else{return}
   var t=anchor.time
   if let previous=anchor.map,let mapping,!previous.frames.isEmpty {
    let index=Int(max(0,min(anchor.time*30,Double(previous.frames.count-1))))
    let (pos,exact)=mapping.locate(previous.frames[index])
    t=Double(pos)/30
    if !exact {error="A jelenet ebben a verzióban nincs meg. A legközelebbi megtartott rész látható."}
   }
   let finished=await player.seek(to:CMTime(seconds:max(0,min(t,max(0,dur-0.05))),preferredTimescale:600),toleranceBefore:.zero,toleranceAfter:.zero)
   guard token==mediaToken,action==navigationID else{return}
   comparisonAnchor=nil
   if finished && anchor.rate>0 && stage == .review && !showSettings {player.play()}
  }
 }
 func install(_ u:URL){player.pause();pendingSeek=nil;mediaToken=UUID();shownURL=u;player.replaceCurrentItem(with:AVPlayerItem(url:u))}
 func toggleFinal(){
  guard let cut,finalReady,duration>0 else{return}
  comparisonAnchor=nil
  navigationID=UUID()
  let action=navigationID
  let wasPlaying=player.rate>0,seconds=player.currentTime().seconds
  showFinal.toggle()
  install(showFinal ? cut.final : cut.url)
  refresh()
  let token=mediaToken,subtitleURL=showFinal ? cut.finalSrt : cut.subtitle
  setSubtitle("")
  Task {
   let subtitles=await Task.detached(priority:.userInitiated){read(subtitleURL)}.value
   guard token==mediaToken else{return}
   setSubtitle(subtitles)
   guard action==navigationID else{return}
   if seconds.isFinite {
    await player.seek(to:CMTime(seconds:max(0,min(seconds,duration)),preferredTimescale:600),toleranceBefore:.zero,toleranceAfter:.zero)
   }
   if token==mediaToken && action==navigationID && wasPlaying && stage == .review && !showSettings {player.play()}
  }
 }
 func seek(_ t:Double){
  guard t.isFinite,duration.isFinite,duration>0 else{return}
  comparisonAnchor=nil;navigationID=UUID()
  playTime=max(0,min(t,duration))
  player.seek(to:CMTime(seconds:playTime,preferredTimescale:600),toleranceBefore:.zero,toleranceAfter:.zero)
 }
}
extension Task where Failure==Never {
 @MainActor func valueOnMain(_ action:@escaping @MainActor(Success)->Void){Task<Void,Never>{action(await self.value)}}
}
struct NativePlayer:NSViewRepresentable {
 let player:AVPlayer
 func makeNSView(context:Context)->AVPlayerView{let v=AVPlayerView();v.player=player;v.controlsStyle = .floating;return v}
 func updateNSView(_ v:AVPlayerView,context:Context){}
}
@MainActor final class BrandedSession:ObservableObject {
 let player=AVPlayer()
 @Published var position=0.0
 private var observer:Any?
 func open(_ url:URL){
  stop();player.replaceCurrentItem(with:AVPlayerItem(url:url));observer=player.addPeriodicTimeObserver(forInterval:CMTime(seconds:0.25,preferredTimescale:600),queue:.main){[weak self] t in Task{@MainActor in self?.position=t.seconds.isFinite ? t.seconds:0}}
 }
 func stop(){player.pause();if let observer{player.removeTimeObserver(observer);self.observer=nil};player.replaceCurrentItem(with:nil);position=0}
}
struct BrandedPlayback:View {
 let review:PlaybackReview;let close:()->Void
 @StateObject private var session=BrandedSession()
 var player:AVPlayer{session.player}
 var position:Double{session.position}
 var body:some View{
  VStack(alignment:.leading,spacing:16){
   HStack{VStack(alignment:.leading,spacing:4){Text(review.title).font(.title2.bold());Text("A megtekintett videóhoz tartozó magyar felirat · nem publikálható próba").font(.callout).foregroundStyle(.secondary)};Spacer();Button("Vissza az ellenőrzéshez",action:close).buttonStyle(.borderedProminent).keyboardShortcut(.cancelAction)}
   HStack(alignment:.top,spacing:16){
    VStack(alignment:.leading,spacing:10){NativePlayer(player:player).aspectRatio(16/9,contentMode:.fit).clipShape(RoundedRectangle(cornerRadius:12));Text(review.captions.first(where:{$0.start<=position && position<$0.end})?.text ?? " ").font(.headline).frame(minHeight:56,alignment:.topLeading)}
    VStack(alignment:.leading,spacing:10){Text("Magyar felirat").font(.headline);if review.captions.isEmpty{Text("Nincs olvasható felirat.").foregroundStyle(.secondary)};ScrollView{LazyVStack(alignment:.leading,spacing:4){ForEach(review.captions){line in Button{player.seek(to:CMTime(seconds:line.start,preferredTimescale:600),toleranceBefore:.zero,toleranceAfter:.zero)}label:{HStack(alignment:.top){Text(time(line.start)).monospacedDigit().foregroundStyle(.secondary).font(.caption);Text(line.text).font(.callout).frame(maxWidth:.infinity,alignment:.leading)}.padding(9).background(line.start<=position && position<line.end ? accent.opacity(0.15):Color.clear,in:RoundedRectangle(cornerRadius:8))}.buttonStyle(.plain)}}}}
    .frame(width:280)
   }
  }.padding(24).frame(width:1000,height:620,alignment:.topLeading).background(StudioPalette.canvas)
  .onAppear{session.open(review.video)}
  .onDisappear{session.stop()}
 }
}
struct Card<Content:View>:View {
 @ViewBuilder var content:Content
 var body:some View{content.padding(14).frame(maxWidth:.infinity,alignment:.leading).background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:16)).overlay{RoundedRectangle(cornerRadius:16).strokeBorder(StudioPalette.outline)}}
}
struct Status:View{
 let title:String;let good:Bool
 var body:some View{Label(title,systemImage:good ? "checkmark.circle.fill":"circle.dashed").font(.callout.weight(.medium)).foregroundStyle(good ? Color.green : Color.secondary)}
}
private struct UnavailableSheet:View {
 @Environment(\.dismiss) private var dismiss
 var body:some View {
  VStack(spacing:16){
   Text("A szükséges projektadatok nem érhetők el.").font(.headline)
   Text("Zárd be ezt az ablakot, majd nyisd meg újra a projektet.")
   Button("Bezárás"){dismiss()}.keyboardShortcut(.cancelAction)
  }.padding(24).background(StudioPalette.paper)
 }
}
private struct StageButtonStyle:ButtonStyle {
 let selected:Bool
 func makeBody(configuration:Configuration)->some View {
  StageSurface(label:configuration.label,selected:selected,pressed:configuration.isPressed)
 }
}
private final class StageHover:ObservableObject {
 @Published var inside=false
}
private struct StageSurface:View {
 let label:ButtonStyleConfiguration.Label
 let selected,pressed:Bool
 @StateObject private var hover=StageHover()
 var body:some View {
  let shape=RoundedRectangle(cornerRadius:10,style:.continuous)
  let rose=StudioPalette.rose
  label
   .foregroundStyle(selected ? Color.white:Color.primary)
   .background(selected ? rose:StudioPalette.paper,in:shape)
   .overlay{
    shape.fill(selected ? Color.black.opacity(pressed ? 0.13:0):rose.opacity(pressed ? 0.15:hover.inside ? 0.06:0))
     .allowsHitTesting(false)
   }
   .overlay{
    shape.strokeBorder(rose.opacity(selected ? 1:hover.inside || pressed ? 0.56:0.19),lineWidth:1)
     .allowsHitTesting(false)
   }
   .padding(.vertical,5).contentShape(Rectangle())
   .onHover{hover.inside=$0}
 }
}
struct StudioView:View {
 static let logo=Bundle.main.url(forResource:"SzimiStudio",withExtension:"icns").flatMap{NSImage(contentsOf:$0)}
 @StateObject private var m=StudioModel()
 let timer=Timer.publish(every:2,on:.main,in:.common).autoconnect()
 var brand:Color {StudioPalette.rose}
 var name:String {m.legacyURL.map{StudioDate.day($0.lastPathComponent)+" · Haul"} ?? m.project.map{StudioDate.title($0.title)} ?? "Nincs kiválasztott projekt"}
 var body:some View {
  Group {
   if m.started {workspace}
   else {
    VStack(spacing:16) {
     if let logo=Self.logo {Image(nsImage:logo).resizable().frame(width:58,height:58)}
     Text(m.startupIssue ? "Nem érem el a projektmappát":m.waitingForFolder ? "A Mac válaszára várok":"Projektek megnyitása")
      .font(.system(size:22,weight:.bold,design:.serif)).foregroundStyle(brand)
     if !m.startupIssue {ProgressView().controlSize(.small)}
     Text(m.startupIssue
      ? "Ellenőrizd, hogy elérhető-e a Studio mappája és a Szimi Studio 2 hozzáfér-e a Dokumentumokhoz. A projektek változatlanok."
      : m.waitingForFolder
      ? "Ha engedélyt kér a Mac, engedélyezd a Dokumentumok elérését. Ha nincs ilyen ablak, válaszd ki a Studio meglévő mappáját."
      : "Ha a Mac engedélyt kér, engedélyezd a Szimi Studio 2 hozzáférését a Dokumentumok mappához.")
      .multilineTextAlignment(.center).foregroundStyle(.secondary).frame(width:420).fixedSize(horizontal:false,vertical:true)
     if m.waitingForFolder || m.startupIssue {
      VStack(spacing:8) {
       Label(root.lastPathComponent,systemImage:"folder").font(.headline)
       Text(m.folderMessage.isEmpty ? root.deletingLastPathComponent().path:m.folderMessage)
        .font(.callout).multilineTextAlignment(.center).foregroundStyle(.secondary)
        .textSelection(.enabled).frame(width:510).fixedSize(horizontal:false,vertical:true)
       HStack {
        if m.startupIssue {Button("Újra"){m.refresh()}}
        Button("Stúdiómappa kiválasztása…"){m.chooseStudioFolder()}
         .buttonStyle(.borderedProminent).tint(brand).accessibilityIdentifier("studio-choose-folder")
       }
      }.padding(16).background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:12))
     }
    }.frame(maxWidth:.infinity,maxHeight:.infinity).background(StudioPalette.canvas)
   }
  }.frame(minWidth:1000,minHeight:660)
 }
 private var workspace:some View{
  VStack(spacing:0){
   HStack(spacing:11){
    HStack(spacing:12){
     if let logo=Self.logo{
      Image(nsImage:logo).resizable().aspectRatio(contentMode:.fit).frame(width:36,height:36).accessibilityHidden(true)
     }
     Text("Beauty by Szimi").font(.system(size:20,weight:.bold,design:.serif)).foregroundStyle(brand)
    }.fixedSize(horizontal:true,vertical:false)
    Spacer()
    Button{
     m.player.pause();m.auditionPlayer.pause()
     guard let project=m.legacyURL?.lastPathComponent ?? m.project?.id,
           let version=m.cut?.id ?? m.activeRevision?.id else{
      m.stage = m.project?.assets.isEmpty == false ? .processing:.sources
      m.error="A Reelshez előbb készíts egy vágott előzetest magyar felirattal. A kész videót később itt alakíthatod álló formátumúvá."
      return
     }
     let seconds=m.haul.flatMap{$0.cut==m.cut ? $0.seconds:nil} ?? m.duration
     m.reelSource=ReelSource(root:root,projects:base,legacyCut:m.cut,project:project,version:version,title:name,
      position:m.playTime.isFinite ? Int(max(0,min(m.playTime,86400))*1000):0,duration:seconds,volume:m.preferences.volume)
    }label:{Label("Reels",systemImage:"film.stack")}.help("Álló rövid videók készítése és kezelése a kiválasztott verzióból").accessibilityIdentifier("studio-reels").disabled(m.isWorking)
    Button{m.managing=true}label:{Label("Projektek",systemImage:"folder.badge.gearshape")}.help("Projektek és tárhely kezelése").disabled(m.isWorking)
    Menu{Button("Projektek kezelése…"){m.managing=true};Divider();ForEach(m.projects){p in Button(StudioDate.title(p.title)){m.openProject(p.id)}};Divider();ForEach(m.legacyProjects,id:\.self){p in Button(StudioDate.day(p.lastPathComponent)+" · korábbi Haul"){m.openLegacy(p)}};Divider();Button("Új üres projekt…"){m.creating=true}}label:{Label(name,systemImage:"folder").font(.headline)}.disabled(m.busy)
    Button{m.creating=true}label:{Label("Új üres projekt",systemImage:"folder.badge.plus")}.help("Külön projekt indul felvételek nélkül. A jelenlegi projekt összes verziója megmarad.").disabled(m.busy)
    Button{m.showHelp=true}label:{Image(systemName:"questionmark.circle").accessibilityLabel("Segítség ehhez a lépéshez")}.help("Segítség ehhez a lépéshez").popover(isPresented:$m.showHelp){VStack(alignment:.leading,spacing:8){Text(stageName(m.stage)).font(.headline);Text(stageHelp).fixedSize(horizontal:false,vertical:true)}.padding(16).frame(width:310)}
    Button{m.openSettings()}label:{Image(systemName:"gearshape").accessibilityLabel("Beállítások")}.help("Beállítások (⌘,)").accessibilityIdentifier("studio-settings")
   }.padding(.horizontal,18).padding(.vertical,7).background(StudioPalette.paper)
   Divider()
   TransferBanner()
   HStack(spacing:8){ForEach(Stage.allCases,id:\.rawValue){s in
    Button{m.stage=s;if s != .review{m.player.pause()};if s != .processing{m.auditionPlayer.pause()}}label:{
     HStack(spacing:6){
      Image(systemName:completed(s) ? "checkmark.circle.fill":s.icon)
       .foregroundStyle(m.stage==s ? Color.white:brand).accessibilityHidden(true)
      Text(stageName(s)).lineLimit(1)
     }.font(.callout.weight(m.stage==s ? .semibold:.medium))
      .padding(.vertical,10).frame(maxWidth:.infinity)
    }.buttonStyle(StageButtonStyle(selected:m.stage==s))
     .accessibilityLabel(stageName(s))
     .accessibilityValue(completed(s) ? "Elkészült" : "")
     .accessibilityRemoveTraits(m.stage==s ? [] : .isSelected)
     .accessibilityAddTraits(m.stage==s ? .isSelected : [])
     .accessibilityIdentifier("stage-\(s.rawValue)")
   }}.padding(.horizontal,18).background(StudioPalette.secondarySurface)
   GeometryReader{viewport in ScrollView{
    VStack(alignment:.leading,spacing:10){
     if !m.error.isEmpty {Label(m.error,systemImage:"exclamationmark.triangle").padding(12).frame(maxWidth:.infinity,alignment:.leading).background(Color.orange.opacity(0.12),in:RoundedRectangle(cornerRadius:10))}
     switch m.stage{
     case .sources:sources(compact:viewport.size.width<1100)
     case .processing:processingPage
     case .review:review(viewport.size.height)
     case .details:details(min(viewport.size.width,1450)-36)
     case .publish:publish(min(viewport.size.width,1450)-36)
     }
    }.padding(.horizontal,18).padding(.vertical,10).frame(maxWidth:1450)
   }.id(m.stage).frame(maxWidth:.infinity,maxHeight:.infinity)}
   if m.stage != .publish || m.cut == nil {
    Divider()
    HStack{
     VStack(alignment:.leading,spacing:3){Text(footerTitle).font(.headline);Text(footerDetail).font(.callout).foregroundStyle(.secondary)}
     Spacer()
     primary.controlSize(.large).buttonStyle(.borderedProminent).tint(accent).font(.body.weight(.semibold))
    }.padding(.horizontal,18).padding(.vertical,9).background(StudioPalette.secondarySurface)
   }
  }.frame(minWidth:1000,minHeight:660)
   .background(StudioPalette.canvas)
   .tint(accent)
   .onAppear {UploadMonitor.shared.start(root)}
   .onReceive(timer){_ in m.refreshIfNeeded()}
   .onReceive(NotificationCenter.default.publisher(for:NSApplication.didBecomeActiveNotification)){_ in m.refresh()}
   .onReceive(NotificationCenter.default.publisher(for:.studioSettings)){_ in m.openSettings()}
   .onChange(of:m.stage){_,stage in if stage != .review{m.player.pause()};if stage != .processing{m.auditionPlayer.pause()}}

   .confirmationDialog("Elkészíted a kijelölt változat 4K-próbáját?",isPresented:$m.trialApproval,titleVisibility:.visible){Button("Jóváhagyom · rövid 4K-próba"){m.approveExportTrial()};Button("Mégsem",role:.cancel){}}message:{Text("A megtekintett változathoz tartozó eredeti képből és hangból, a magyar felirattal. Ez teszt, nem végleges arculatos videó, nem tölthető fel.") }
   .sheet(item:$m.reelSource){source in ReelsView(source:source,close:{m.reelSource=nil})}
   .sheet(isPresented:$m.managing){ProjectShelf(studio:m,root:root,base:base)}
   .onReceive(NotificationCenter.default.publisher(for:Notification.Name("Studio2.finishProject"))){_ in m.managing=true}
   .sheet(item:$m.cutRequest){request in
    CutReview(request:request,commit:{lo,hi in m.applyExclusion(request,lo,hi)},cancel:{m.cutRequest=nil})
   }
   .confirmationDialog("Kivágod a kamerabeállításra javasolt részt?",isPresented:$m.prerollConfirmation,titleVisibility:.visible){Button("Kivágás új változatba"){m.applyPreroll()};Button("Mégsem",role:.cancel){}}message:{Text("A köszöntés előtti rész kerülne ki. Az eredeti felvétel és a korábbi változat megmarad. A 350 ms felvezetést megőrizzük.") }
   .confirmationDialog("Arculatos 4K technikai próba?",isPresented:$m.brandMasterApproval,titleVisibility:.visible){Button("Jóváhagyom · rövid arculatos 4K próba"){m.renderBrandMaster()};Button("Mégsem",role:.cancel){}}message:{Text("Az eredeti felvételekből készült 4K képet és a megtekintett arculati előzetes pontos hangját és grafikáit használjuk. Vízjeles próba; nincs feltöltés.")}
   .sheet(item:$m.playbackReview){review in BrandedPlayback(review:review,close:{m.playbackReview=nil})}
   .sheet(item:$m.cameraRequest){request in
    CameraReview(project:request.project,plan:request.plan,line:request.line,pairs:request.pairs,folder:base.appendingPathComponent(request.project.id),decoder:root.appendingPathComponent(".local/bin/ffmpeg")){id in m.switchCamera(id,request)}
   }
   .sheet(isPresented:$m.correctingCaption){CaptionCorrection(model:m)}
   .sheet(isPresented:$m.creating){VStack(alignment:.leading,spacing:20){Text("Új üres projekt").font(.title2.bold());Text("Adj nevet a projektnek. A felvételeket a következő lépésben adhatod hozzá. A meglévő projektek és verzióik megmaradnak.").fixedSize(horizontal:false,vertical:true);TextField("Például: januári bevásárlás",text:$m.newTitle).textFieldStyle(.roundedBorder);HStack{Button("Mégsem"){m.creating=false};Spacer();Button("Projekt létrehozása"){m.newProject();m.creating=false}.buttonStyle(.borderedProminent).disabled(m.newTitle.trimmingCharacters(in:.whitespaces).isEmpty)}}.padding(28).frame(width:460).background(StudioPalette.canvas)}
   .sheet(isPresented:$m.linkingPrice){if let p=m.project{PriceLinkView(rows:(p.receiptRows ?? []).filter{$0.verified && $0.kind=="product"},duration:m.duration,position:m.playTime,caption:m.chosenPriceSuggestion?.caption ?? m.selectedLine?.text ?? "",suggestion:m.chosenPriceSuggestion,saving:m.isWorking,message:m.error,save:m.linkPrice,close:{m.linkingPrice=false;m.chosenPriceSuggestion=nil})}else{UnavailableSheet()}}
   .sheet(item:$m.metadataEdit){request in
    MetadataEditor(request,signature:m.preferences.youtubeSignature,close:{m.metadataEdit=nil},saved:{m.metadataSaved(request)})
   }
   .sheet(isPresented:$m.editingPackage){if let p=m.project,let draft=m.localPackage{PackageReviewView(folder:base.appendingPathComponent(p.id),draft:draft,signature:m.preferences.youtubeSignature,saving:m.busy,message:m.error,onSave:{title,description,chapters,chosen,expected in m.savePackage(title,description,chapters,chosen,expected:expected)},onClose:{m.editingPackage=false})}else{UnavailableSheet()}}
   .sheet(isPresented:$m.reviewingReceipts,onDismiss:{m.receiptReviewClosed()}){if let p=m.project{ReceiptReviewView(projectDir:base.appendingPathComponent(p.id),assets:p.assets,report:m.receiptReport(),verified:p.receiptRows ?? [],saving:m.isWorking,message:m.error,savedToken:m.savedReceiptToken,onSave:m.saveReceipt,onClose:{m.reviewingReceipts=false})}else{UnavailableSheet()}}
   .sheet(item:$m.deviceSession){session in
    DeviceImportView(folder:session.folder(in:base),initialKind:m.importFilter,onImport:{urls in
     guard m.deviceSession?.id==session.id else{return}
     m.deviceSession=nil
     guard session.accepts(m.project?.id) else{
      m.error="Másik projekt aktív. A másolatokat megőriztük itt: "+session.folder(in:base).path
      return
     }
     m.addSources(urls,staged:true)
    },onClose:{m.deviceSession=nil})
   }
   .sheet(isPresented:$m.showSettings){StudioSettings(model:m,root:root,projects:base)}
 }
 func stageName(_ stage:Stage)->String {
  stage == .publish && m.project != nil && m.legacyURL == nil ? "Feltöltési próba" : stage.title
 }
 func completed(_ stage:Stage)->Bool {
  if m.legacyURL != nil {
   guard let h=m.haul,h.cut==m.cut else{return false}
   switch stage{
   case .sources:return h.videos>0
   case .processing:return h.final && h.finalSubtitles
   case .review:return h.preview
   case .details:return h.image && h.metadata
   case .publish:return false
   }
  }
  switch stage{
  case .sources:return !m.basket.edited && m.sourceRecovery==nil && !m.preparation.importFailed && m.project?.assets.contains(where:{$0.role=="video" && $0.verified})==true
  case .processing:
   guard let revision=m.activeRevision,!m.basket.edited else{return false}
   return ["technicalPreview","draftSubtitle"].allSatisfy{kind in revision.artifacts.contains{$0.kind==kind && $0.verified}}
  case .review:return m.activeRevision?.contentApproved==true
  case .details:return m.localPackage?.images.contains(where:{$0.kind=="brand"})==true && !m.packageNeedsBrandAlignment
  case .publish:return false
  }
 }
 private var stageHelp:String {
  switch m.stage {
  case .sources:return "Húzd ide a fájlokat, vagy kattints a Hozzáadás gombra. A hozzáadás még csak válogatás. A lent látható gomb indítja a másolást. A Csak importálás után a feldolgozást külön indíthatod. A korábbi vágás és az eredetik megmaradnak."
  case .processing:return "A képekből szöveget olvasok ki. Több videónál ellenőrizd a képet és a főhangot. A magyar felirat után az előzetesben átnézheted a szüneteket és az árakat."
  case .review:return m.legacyURL != nil ? "A Videóverzió menüben ugyanannál a jelenetnél hasonlíthatod össze a vágásokat. Egy feliratsorra kattintva oda ugorhatsz." : "A feliratsorral a megfelelő jelenetre ugorhatsz. A technikai próba még nem végleges videó."
  case .details:return m.cut == nil ? "Az adatlap és a videófájl állapota a kiválasztott változathoz tartozik." : "A Szerkesztés gombbal módosíthatod a címet, a leírást és a fejezeteket. Minden változathoz külön helyi adatlap tartozik. Az eredeti visszaállítható."
  case .publish:return m.cut == nil ? "A technikai próbák helyben maradnak." : "A képre vagy egy fejezetre kattintva megnézheted a végleges videót. A csatorna és a csomag ellenőrzése nem küld videót a YouTube-ra. A privát feltöltés és a nyilvános közzététel külön jóváhagyást kér."
  }
 }
 func sources(compact:Bool)->some View{
  VStack(alignment:.leading,spacing:10){
   if !m.isWorking && (m.basket.edited || (m.legacyURL != nil && !m.basket.items.isEmpty)) {SourcePlanBar(model:m)}
   if let dir=m.legacyURL {
    ProjectFiles(model:m,project:dir,cut:m.cut,versions:m.cuts,select:m.select,compact:compact).id(m.cut?.url ?? dir)
   }
   else if let p=m.project{
    SourceRecoveryNotice(model:m)
    SourceBoard(model:m).id(p.id)
    if let groups=p.sourceGroups,!groups.isEmpty{
     Card{VStack(alignment:.leading,spacing:9){
      Label("Valószínűleg összetartozó felvételek",systemImage:"film.stack").font(.headline)
      ForEach(Array(groups.enumerated()),id:\.offset){_,g in
       VStack(alignment:.leading,spacing:3){
        Text(g.names.joined(separator:" · ")).font(.callout.weight(.medium))
        Text("\(g.names.count) klip · összesen "+time(g.durationSeconds)).font(.caption).foregroundStyle(.secondary)
       }
      }
      Text("A fájlsorrend és a kamera ideje alapján javaslat. Nem fűzzük össze automatikusan; a folytonosságot még ellenőrizni kell.").font(.caption).foregroundStyle(.secondary)
     }}
    }
   }else{Card{Text("Hozz létre egy üres projektet a kezdéshez.")}}
  }
 }
 @ViewBuilder var processingPage:some View{
  if m.legacyURL==nil{processing}
  else if let c=m.cut{
   HStack{
    Picker("Videóverzió",selection:Binding(get:{c.id},set:{id in if let next=m.cuts.first(where:{$0.id==id}){m.select(next)}})){
     ForEach(m.cuts){v in Text("v\(v.id)"+(v==m.cuts.first ? " · legfrissebb":"")).tag(v.id)}
    }.frame(width:220)
    Spacer()
    Button("Projektfájlok"){m.stage = .sources}
    Button("Újraellenőrzés"){m.haul=nil;m.refresh()}
   }
   if let h=m.haul,h.cut==c{HaulProgressView(current:h)}
   else{ProgressView("Helyi fájlok ellenőrzése…")}
  }else{Text("Ehhez a projekthez nincs kiválasztható előzetes.")}
 }
 var processing:some View{
  VStack(alignment:.leading,spacing:18){
   SourceRecoveryNotice(model:m)
   if let j=m.resumableExport,!m.isWorking{
    Card{VStack(alignment:.leading,spacing:8){
     Text("A 4K-próba félbemaradt").font(.headline)
     let branded = j.kind=="brand-master-trial"
     Text(branded ? "Ellenőrizzük az arculatot, a képet és a hangot. A már ellenőrzött képszakaszokat megtartjuk. Csak a hiányzó vagy sérült részeket kódoljuk újra." : "Ellenőrizzük a vágást és a forrásokat. Csak a hiányzó vagy sérült képszakaszokat számoljuk újra.").foregroundStyle(.secondary)
    }}
   }
   if let p=m.project {ProcessingPath(model:m,project:p)}
   if m.awaitingJobStart {HStack{ProgressView().controlSize(.small);Text("A feladat indítása…")}}
   else if let j=m.currentJob, j.status != "succeeded" || !["import","draft","analysis","receipt-scan"].contains(j.kind){Card{VStack(alignment:.leading,spacing:12){Label(j.detail,systemImage:j.status=="failed" ? "exclamationmark.circle":"waveform").font(.title3.bold());ProgressView(value:Double(j.done),total:Double(max(1,j.total)));Text("\(j.done) / \(j.total) · "+(["running":"Fut","succeeded":"Befejeződött","failed":"Hiba","interrupted":"Megszakadt"][j.status] ?? j.status)).foregroundStyle(.secondary);if j.status=="running" && !m.busy && !m.workerBusy,let p=m.project,!projectLockHeld(base.appendingPathComponent(p.id)){Button("Megszakadt feladat ellenőrzése"){m.recover()}};if let a=j.asrCheckpoint{Label(a.reused ? "Ellenőrzött átirat újrahasználva":"Új magyar átirat elkészült",systemImage:"checkmark.circle").foregroundStyle(.secondary)};if let c=j.previewCheckpoint{Text("\(c.cachedSections) / \(c.sections) képszakasz újrahasználva").font(.callout).foregroundStyle(.secondary)};if let b=j.storageBudget{Text(b.uniqueNew==0 ? "A kijelölt fájlok már megvannak és ellenőrzöttek." : "Becsült tárhelyigény: "+size(b.requiredBytes)+" · szabad: "+size(b.availableBytes)).font(.callout).foregroundStyle(.secondary)};if m.canResumeDraft{Text("Folytatáskor az ellenőrzött részek megmaradnak, csak a szükséges feldolgozás fut újra.").foregroundStyle(.secondary)};if j.status=="succeeded",["brand-sample","brand-trial","brand-review","brand-master-trial","export-trial","approved-export-trial","benchmark"].contains(j.kind){Button("Próbarender megnyitása"){m.openTestOutput()}}}}}
   if let p=m.project, p.assets.isEmpty && !m.isWorking {
    Card{Label("Először a Felvételek lapon jelöld ki a fájlokat, majd indítsd el az importálást.",systemImage:"folder.badge.plus")}
   } else if let p=m.project, !m.isWorking, m.preparation.next == .process {
    Card{VStack(alignment:.leading,spacing:4){
     Label("A másolatok elkészültek",systemImage:"checkmark.circle.fill").font(.headline)
     Text(p.assets.isEmpty ? "Válassz felvételeket." : m.sourcePlan).foregroundStyle(.secondary)
    }}
   }
   if let p=m.project,!m.basket.edited,m.sourceRecovery==nil,!m.preparation.importFailed,p.assets.filter({$0.role=="video"}).count>1,
      p.analysis != nil || m.preparation.next == .oneAudible || (m.currentJob?.kind=="analysis" && m.currentJob?.status=="failed") {
    Card{VStack(alignment:.leading,spacing:12){
     Label("Kép és főhang kiválasztása",systemImage:"headphones").font(.headline)
     Text("Egy fájl képével készül az előzetes. Külön főhang esetén csak a közös időszak kerül bele. A többi klip megmarad.").font(.callout)
     Text("A RØDE mikrofon bármelyik kamerán lehet. Figyeld a beszéd tisztaságát, a zajt és a visszhangot. A hangerő önmagában nem minőségjelző.").foregroundStyle(.secondary)
     ForEach(p.assets.filter{$0.role=="video"}){a in
      HStack{Image(systemName:m.audition==a ? "checkmark.circle.fill":"video");VStack(alignment:.leading){Text(a.name);Text(a.device+" · "+time(a.duration)).font(.caption).foregroundStyle(.secondary)};Spacer();if a.audible{Button("Meghallgatom"){m.listen(a)}.disabled(m.isWorking)}else{Label("Nincs hangsáv",systemImage:"speaker.slash").foregroundStyle(.secondary)}}
     }
     let pairs=m.cameraPairs()
     if !pairs.isEmpty{
      Divider()
      if let evidence=p.analysis?.pictureEvidence,!evidence.isEmpty{
       Text("Képminőségi javaslat · három közös jelenet alapján").font(.headline)
       ForEach(Array(evidence.enumerated()),id:\.offset){_,item in
        if let id=item.suggestedPicture,pairs.contains(where:{$0.matches(item.first,item.second)}),let a=p.assets.first(where:{$0.id==id}){
         Label("Ellenőrizd elsőként: "+a.name,systemImage:"camera.viewfinder")
         Button("Ezt választom képnek"){m.pictureChoice=id;m.syncConfirmed=false;m.syncFramesReady=false}.disabled(m.isWorking)
        }else{Label("Nincs egyértelmű képelőny. Válassz megtekintés után.",systemImage:"eye")}
       }
       Text("Az expozíció és részletesség becslése nem helyettesíti a jelenet ellenőrzését.").font(.caption).foregroundStyle(.secondary)
      }
      if (p.analysis?.pictureWarnings ?? 0)>0{Label("Néhány képminta nem olvasható; nézd meg a kamerákat kézzel.",systemImage:"exclamationmark.triangle").foregroundStyle(.orange)}
      if let coverage=p.analysis?.groupCoverage,!coverage.isEmpty{
       GroupCoverageSummary(coverage:coverage,assets:p.assets)
      }
      Text("Külön kép- és hangforrás").font(.headline)
      Picker("Kép",selection:$m.pictureChoice){Text("Válassz kamerát").tag("");ForEach(p.assets.filter{a in pairs.contains{$0.first==a.id || $0.second==a.id}}){a in Text(a.name).tag(a.id)}}.onChange(of:m.pictureChoice){_,_ in if !m.validPair{m.audioChoice=""};m.syncConfirmed=false;m.syncFramesReady=false}
      Picker("Főhang",selection:$m.audioChoice){Text("Válassz kamerát").tag("");ForEach(p.assets.filter{a in a.id==m.pictureChoice || pairs.contains{$0.matches(m.pictureChoice,a.id)}}){a in Text(a.name).tag(a.id)}}.disabled(m.pictureChoice.isEmpty).onChange(of:m.audioChoice){_,_ in m.syncConfirmed=false;m.syncFramesReady=false}
      Button("Azonos jelenet két hangmintája"){m.prepareAB()}.disabled(m.isWorking || !m.validPair)
      InitialCameraSelection(model:m,project:p,folder:base.appendingPathComponent(p.id),decoder:root.appendingPathComponent(".local/bin/ffmpeg"))
      if m.validPair,let ab=p.audioAB,ab.analysis==p.analysis?.path,ab.picture==m.pictureChoice,ab.audio==m.audioChoice{
       HStack{Button("A · kép kamerájának hangja"){m.playAB(0)};Button("B · kijelölt főhang"){m.playAB(1)};Button("Leállítás"){m.auditionPlayer.pause()}}
       if ab.stats.count==2{Text("Eredeti túlvezérlésre utaló minták: A \(String(format:"%.2f",ab.stats[0].clippedFraction*100))% · B \(String(format:"%.2f",ab.stats[1].clippedFraction*100))%. A meghallgatási hangerő egységesítve.").font(.caption).foregroundStyle(.secondary)}
       Toggle("Meghallgattam a mintákat és a kamera összhangját is ellenőriztem.",isOn:$m.syncConfirmed).disabled(!m.syncFramesReady)
       Button("Felirat és előzetes a kijelölt kép és hang alapján"){m.draftSynced()}.buttonStyle(.borderedProminent).disabled(m.isWorking || !m.syncConfirmed || !m.syncFramesReady)
      }
     }else if p.analysis != nil{Label("A szinkron nem elég biztos. Maradj egy kameránál.",systemImage:"exclamationmark.triangle").foregroundStyle(.orange)}
     if let a=m.audition{
      NativePlayer(player:m.auditionPlayer).aspectRatio(16/9,contentMode:.fit).frame(maxHeight:250).clipShape(RoundedRectangle(cornerRadius:10))
      Label(a.name,systemImage:"headphones")
      Text("Ez csak egykamerás próba: a kiválasztott felvétel képe és hangja együtt marad. A többi kamera anyaga megmarad.").font(.callout).foregroundStyle(.secondary)
      Button("Felirat és előzetes csak ebből a fájlból"){m.draftChosen()}.buttonStyle(.borderedProminent).disabled(m.isWorking)
     }
    }}
   }
   if let p=m.project,p.assets.contains(where:{$0.role=="receiptCandidate"}){
    Card{VStack(alignment:.leading,spacing:10){
     Text("Blokkfotók és árak").font(.headline)
     Text("\(p.assets.filter{$0.role=="receiptCandidate"}.count) blokkfotó · \(p.receiptRows?.filter{$0.verified}.count ?? 0) ellenőrzött tétel").foregroundStyle(.secondary)
     let docs=m.receiptReport()
     let incomplete=docs.isEmpty || docs.contains{$0.lines.isEmpty}
     if m.preparation.scanAttempted && incomplete{Label("Van még olvasatlan blokkfotó.",systemImage:"exclamationmark.triangle").foregroundStyle(.orange)}
     HStack{
      if incomplete{Button(p.receiptScan==nil ? "Blokkok beolvasása":"Kimaradt képek beolvasása"){m.scanReceipts(resume:true)}}
      if p.receiptScan != nil{Button("Összes újraolvasása"){m.scanReceipts()}}
      if docs.contains(where:{!$0.lines.isEmpty}){Button("Árak ellenőrzése"){m.reviewingReceipts=true}.buttonStyle(.borderedProminent)}
     }.disabled(m.isWorking)
     Text("A képekről felismert árakat ellenőrizd az akciókkal együtt. Az árkártya helyét az előzetesben hagyhatod jóvá.").font(.callout).foregroundStyle(.secondary)
    }}
   }
   if m.activeRevision != nil {
   Card{VStack(alignment:.leading,spacing:10){
    Text("Arculat és minőség").font(.headline)
    Status(title:"Ellenőrzött arculati próba",good:m.currentBrandReview != nil)
    Status(title:"4K arculati próba",good:m.currentBrandMaster != nil)
    if let audit=m.currentBrandMaster?.audioAudit ?? m.currentBrandReview?.audioAudit{
     Status(title:String(format:"Kész hangsáv: %.1f LUFS · %.1f dBTP",audit.lufs,audit.truePeakDBTP),good:audit.passed)
    }else if m.currentBrandMaster != nil || m.currentBrandReview != nil{
     Text("Ez a korábbi próba még nem tartalmaz mentett hangosságmérést.").font(.caption).foregroundStyle(.secondary)
    }
    Text("A technikai és arculati próbák nem publikálhatók. A termékárak és a tartalom jóváhagyása külön szükséges.").foregroundStyle(.secondary)
   }}
   }
  }
 }
 func review(_ available:CGFloat)->some View{
  VStack(alignment:.leading,spacing:10){
   if let cut=m.cut{
    HStack{Picker("Videóverzió",selection:Binding(get:{cut.id},set:{id in if let c=m.cuts.first(where:{$0.id==id}){m.select(c)}})){ForEach(m.cuts){c in Text("v\(c.id)"+(c==m.cuts.first ? " · legfrissebb":"")).tag(c.id)}}.frame(maxWidth:250);ReviewMenu(model:m);Spacer();Status(title:m.finalReady ? "4K60 is elkészült":"Csak előzetes",good:m.finalReady);if m.finalReady{Button(m.showFinal ? "Előzetes lejátszása":"4K változat"){m.toggleFinal()}}}
   }
   if m.legacyURL==nil,let r=m.activeRevision,let p=m.project{HStack{Text("v\(r.id) · technikai próba").font(.headline);ReviewMenu(model:m)
    ReviewActions(model:m,revision:r)
    Button{if let line=m.selectedLine{m.requestSentenceCut(line)}else{m.requestCut()}}label:{
     Label(m.selectedLine == nil ? "Kivágás innen…":"Mondat kivágása…",systemImage:"scissors")
    }.disabled(m.isWorking || m.duration<=0).accessibilityIdentifier("review-cut")
    Spacer();if p.revisions.count>1{Menu("Korábbi változat"){ForEach(p.revisions){rev in Button("v\(rev.id)"){m.restore(rev.id)}}}.disabled(m.busy)}}}
   if m.cut != nil || m.activeRevision != nil{
    GeometryReader{geo in
     HStack(alignment:.top,spacing:12){
      PreviewControls(model:m)
      if m.captionsVisible {PreviewCaptions(model:m).frame(width:min(380,max(280,geo.size.width*0.27)))}
     }
    }.frame(height:max(300,min(available-60,620)))
   if m.legacyURL==nil,let p=m.project,p.assets.contains(where:{$0.role=="receiptCandidate"}){
    let reports=m.receiptReport()
    HStack{
     if reports.isEmpty || reports.contains(where:{$0.lines.isEmpty}){
      Label("Van még olvasatlan blokkfotó.",systemImage:"exclamationmark.triangle")
      Button("Kimaradt képek beolvasása"){m.player.pause();m.scanReceipts(resume:true)}.disabled(m.isWorking)
     }
     if reports.contains(where:{!$0.lines.isEmpty}){
      Button("Árak ellenőrzése"){m.player.pause();m.reviewingReceipts=true}.disabled(m.isWorking)
     }
    }
   }
   if m.legacyURL==nil,let r=m.activeRevision,let p=m.project,let pauses=r.plan?.pauses,!pauses.isEmpty{
    Card{DisclosureGroup("Hosszabb szünetek (\(pauses.count))"){
     VStack(alignment:.leading,spacing:10){
      Text("Ezeken a részeken nem találtam beszédet. Nézd meg, mutatsz-e valamit a kamerának. A szünetek a videóban maradnak, amíg nem kéred a kivágásukat.").foregroundStyle(.secondary)
      ForEach(pauses){gap in
       HStack{
        Text(time(Double(gap.startMs)/1000)+" – "+time(Double(gap.endMs)/1000)).monospacedDigit()
        Spacer()
        Button("Visszanézés"){m.seek(Double(gap.startMs)/1000-1.5);m.player.play()}
        Button("Kivágás ellenőrzése…"){
         guard m.project?.id==p.id,m.activeRevision?.id==r.id else{return}
         m.requestCut(start:gap.startMs,end:gap.endMs)
        }
       }
      }
     }.disabled(m.isWorking)
    }}
   }
   if m.legacyURL==nil,let r=m.activeRevision,(49...79).contains(r.duration){
    Card{VStack(alignment:.leading,spacing:10){
     if r.canonicalFPS != 60{Button("Régi előzetes időzítésének frissítése"){m.rebuildTimeline()}.disabled(m.isWorking).help("A vágások és a felirat megmaradnak, új változat készül.")}
     HStack{Label("Arculatos előzetes",systemImage:"sparkles").font(.headline);Spacer();Button(m.currentBrandProposal == nil ? "Terv előkészítése":"Terv frissítése"){m.planBrand()}.disabled(m.isWorking)}
     if let proposal=m.currentBrandProposal{
      Text("Javaslat: "+String(format:"%.1f",proposal.hookSeconds)+" mp-es nyitány · "+String(proposal.priceCount)+" ellenőrzött árjelenet · "+String(proposal.ctaCount)+" feliratkozási animáció").font(.callout)
      ForEach(proposal.warnings,id:\.self){warning in Label(warning,systemImage:"info.circle").font(.caption).foregroundStyle(.secondary)}
      if let suggestion=proposal.preroll{
       VStack(alignment:.leading,spacing:6){Label("Javasolt tisztább kezdés",systemImage:"scissors").font(.headline);Text("0:00 – "+time(Double(suggestion.endMs)/1000)+" · ellenőrizendő");Text("Köszöntés: "+suggestion.greeting).font(.callout);Text(suggestion.evidence.joined(separator:" · ")).font(.caption).foregroundStyle(.secondary);HStack{Button("Ugrás a javasolt kezdéshez"){m.previewPreroll()};Button("Kivágás javaslatának alkalmazása"){m.requestPreroll()}.disabled(m.isWorking)}}
      }
      HStack{Button("Arculatos próba elkészítése"){m.renderBrandReview()}.buttonStyle(.borderedProminent).disabled(m.isWorking);if m.currentBrandReview != nil{Button("Elkészült próba megnyitása"){m.openBrandReview()}}}
      Text("A render előtt a tervet újra ellenőrzöm. Az anyag fejlesztői próba, nem publikálható.").font(.caption).foregroundStyle(.secondary)
     }else{Text("A meglévő magyar feliratból és ellenőrzött árakból javaslatot készítek, fiktív ár nélkül.").foregroundStyle(.secondary)}
    }}
   }
    if m.legacyURL==nil,let p=m.project,let r=m.activeRevision,(p.receiptRows ?? []).contains(where:{$0.verified && $0.kind=="product"}){
     Card{VStack(alignment:.leading,spacing:8){HStack{Text("Jelenetekhez kapcsolt árak").font(.headline);Spacer();Button("Ár hozzáadása ennél a jelenetnél"){m.chosenPriceSuggestion=nil;m.linkingPrice=true}.disabled(m.busy || m.duration<5)}
      ForEach((p.priceEvents ?? []).filter{$0.revision==r.id && $0.verified}){ev in Button{m.seek(Double(ev.startMs)/1000)}label:{HStack{Text(time(Double(ev.startMs)/1000)).monospacedDigit();Text(ev.name);Spacer();Text(ev.unitPrice+" Ft / "+ev.unit);Text("Mentett terv").font(.caption).foregroundStyle(.secondary)}}.buttonStyle(.plain)}
      if (p.priceEvents ?? []).contains(where:{$0.revision==r.id && !$0.verified}) {
       Label("Módosult egy tétel. Az érintett árkártyát újra ellenőrizd.",systemImage:"exclamationmark.triangle")
      }
      Divider()
      HStack{Text("Javasolt termékjelenetek").font(.headline);Spacer();Button(m.currentPriceSuggestions==nil ? "Termékek keresése a beszédben":"Újrakeresés"){m.preparePriceSuggestions()}.disabled(m.isWorking)}
      if let proposal=m.currentPriceSuggestions{
       if proposal.items.isEmpty{Text("Nincs további egyértelmű szöveges találat. Az ár kézzel is hozzákapcsolható.").foregroundStyle(.secondary)}
       ForEach(proposal.items){item in
        HStack(alignment:.top,spacing:12){
         Image(systemName:item.preferred==nil ? "questionmark.circle":"tag").foregroundStyle(.secondary)
         VStack(alignment:.leading,spacing:4){
          Text(time(Double(item.startMs)/1000)+" · "+item.caption).font(.callout)
          Text(item.matches.map{$0.name+" ("+$0.store+")"}.joined(separator:" · ")).font(.caption).foregroundStyle(.secondary)
          if item.preferred==nil{Text("Több lehetőség vagy bizonytalan egyezés.").font(.caption).foregroundStyle(.orange)}
         }
         Spacer();Button("Ellenőrzöm"){m.openPriceSuggestion(item)}.disabled(m.isWorking)
        }
       }
      }else{Text("A helyi magyar szövegből keresek egyezéseket a már ellenőrzött blokktermékekhez. Nem kerül ki ár jóváhagyás nélkül.").font(.caption).foregroundStyle(.secondary)}
      Text("A blokk módosítása után az árkapcsolatot újra kell ellenőrizni.").font(.caption).foregroundStyle(.secondary)
     }}
    }
    if m.legacyURL==nil,m.localPackage != nil{
     Card{HStack{VStack(alignment:.leading,spacing:4){Text("Ez legyen az indexkép?").font(.headline);Text("Állítsd meg a videót egy előnyös pillanatban. A képkocka eredeti marad, az arculati képek újragenerálhatók.").font(.caption).foregroundStyle(.secondary)};Spacer();Menu("Képkocka mentése"){ForEach(0..<3,id:\.self){i in Button("Képkocka "+String(i+1)+" cseréje"){m.selectThumbFrame(i)}}}.disabled(m.isWorking)}}
    }
    if m.legacyURL==nil,let line=m.selectedLine{Card{VStack(alignment:.leading,spacing:8){Text("Kijelölt mondat").font(.headline);Text(line.text);HStack{Button("Felirat javítása"){m.correctedText=line.text;m.correctingCaption=true}.disabled(m.busy);if m.cameraPairs().contains(where:{$0.first==m.activeRevision?.plan?.asset || $0.second==m.activeRevision?.plan?.asset}){Button("Másik kamerakép…"){m.requestCamera(line)}.disabled(m.isWorking || line.end-line.start<0.5)}}}}}
   }else{Card{Text("Még nincs megtekinthető változat. A Felvételek oldalon indíthatsz új projektet.")}}
  }
 }
 func details(_ width:CGFloat)->some View{
  VStack(alignment:.leading,spacing:18){
   if let c=m.cut{
    let summary=m.haul?.cut == c ? m.haul:nil
    LegacyMetadataReview(cut:c,summary:summary,width:width,versions:m.cuts,select:m.select,edit:m.editMetadata)
     .id(c.final.path)
   }else if let r=m.activeRevision,let p=m.project{
    Card{VStack(alignment:.leading,spacing:12){
     Label("v\(r.id) · Helyi piszkozat",systemImage:"doc.text").font(.headline)
     if let d=m.localPackage{
      HStack(alignment:.top,spacing:16){if d.images.indices.contains(d.chosen),let img=NSImage(contentsOf:base.appendingPathComponent(p.id).appendingPathComponent(d.images[d.chosen].path)){Image(nsImage:img).resizable().aspectRatio(16/9,contentMode:.fit).frame(width:280).clipShape(RoundedRectangle(cornerRadius:9))}
       VStack(alignment:.leading,spacing:8){Text(d.title).font(.title3.bold());Text(d.description.isEmpty ? "A leírás még nincs megadva.":d.description).lineLimit(5);if m.packageNeedsBrandAlignment{Button("Adatlap igazítása az arculatos videóhoz"){m.alignPackageBrand()}.buttonStyle(.borderedProminent).disabled(m.isWorking)};Button("Adatlap és képek szerkesztése"){m.editingPackage=true}.disabled(m.isWorking || m.packageNeedsBrandAlignment);Button("Három arculati indexkép készítése"){m.prepareVisuals()}.disabled(m.isWorking)}}
     }else{Text("Készíts három változatlan képkockát, majd add meg az adatlapot.").foregroundStyle(.secondary);Button("Helyi adatlap előkészítése"){m.preparePackage()}.buttonStyle(.borderedProminent).disabled(m.busy)}
     Status(title:"Technikai előzetes (nem végleges)",good:true)
     if m.savedTrial != nil && m.currentTrial==nil {
      HStack{
       Button("Korábbi 4K-próba"){m.openSavedTrial()}
       Text("A pontosabb vágás miatt új próba és jóváhagyás szükséges.").font(.callout).foregroundStyle(.secondary)
      }
     }
     if let trial=m.currentTrial{Status(title:"Jóváhagyott rövid 4K60 próba elkészült",good:true);HStack{Text(String(format:"%.1f mp feldolgozási idő",trial.seconds)).foregroundStyle(.secondary);Spacer();Button("4K-próba lejátszása"){m.openSavedTrial()}}}
     else if (1...90).contains(r.duration){Button("Rövid 4K60 próba jóváhagyása"){m.trialApproval=true}.disabled(m.isWorking)}
     else{Text("A 4K technikai próba csak 1–90 másodperces fejlesztői anyaghoz érhető el.").font(.caption).foregroundStyle(.secondary)}
     if let master=m.currentBrandMaster{
      Status(title:"Arculatos 4K technikai próba · nem publikálható",good:true)
      Text(String(format:"%.1f mp feldolgozási idő",master.seconds)).font(.caption)
      Button("Arculatos 4K próba megnyitása"){m.openBrandMaster()}
     }else if m.currentTrial != nil && m.currentBrandReview != nil{
      Button("Arculatos 4K próba készítése"){m.brandMasterApproval=true}.disabled(m.isWorking)
      Text("Az ellenőrzött 4K eredetire kerülnek a külön renderelt átlátszó grafikák.").font(.caption).foregroundStyle(.secondary)
     }
     Status(title:"Publikálható arculati csomag",good:false)
     Text("Az adatlap változatonként külön mentődik. A teljes végleges videó és jóváhagyott indexkép hiányában nem indítható feltöltés.").font(.callout).foregroundStyle(.secondary)
    }}
   }else{Card{Text("A teljes arculati és tartalmi előzetes hiányzik. Az új motor nem készít még publikálható csomagot.")}}
  }
 }
 func publish(_ width:CGFloat)->some View{VStack(alignment:.leading,spacing:18){
  if let c=m.cut {
   let summary=m.haul?.cut == c ? m.haul:nil
   ChannelDelivery(cut:c,root:root,summary:summary,width:width,edit:m.editMetadata)
    .id([c.final.path]+(summary.map{Array($0.stamp.dropFirst(2))} ?? []))
  }else{Card{Label("Technikai próba · csak helyi szimuláció",systemImage:"lock.shield")}}
  if m.legacyURL==nil,m.activeRevision != nil{
   if m.currentBrandProposal != nil && (m.currentBrandMaster == nil || m.localPackage?.metadataPath == nil || m.localPackage?.thumbnailPath == nil || m.packageNeedsBrandAlignment){
    Card{VStack(alignment:.leading,spacing:8){Label("Az arculati próbacsomag még hiányos",systemImage:"exclamationmark.circle").font(.headline);Text("Előbb készítsd el az ellenőrzött 4K próbát, majd mentsd az aktuális adatlapot és indexképet.").foregroundStyle(.secondary);Button("Vissza a YouTube-adatlaphoz"){m.stage = .details}}}
   }else if m.currentBrandMaster != nil,let d=m.localPackage,d.chapters.split(whereSeparator:{$0.isNewline}).filter({!$0.trimmingCharacters(in:.whitespaces).isEmpty}).count<3{
    Card{VStack(alignment:.leading,spacing:8){Label("A fejezetek még hiányoznak",systemImage:"list.bullet.rectangle").font(.headline);Text("A YouTube-feltöltő legalább három, 0:00-kor induló, minimum tíz másodperces fejezetet igényel. A piszkozatod megmarad.").foregroundStyle(.secondary);Button("Fejezetek szerkesztése"){m.stage = .details;m.editingPackage=true}.disabled(m.isWorking)}}
   }else{DeliverySimulation(record:m.currentSimulation,stale:m.simulationStale,busy:m.isWorking,run:m.simulateDelivery).id(m.deliveryBinding)}
  }
 }}
 var footerTitle:String{
  if m.busy || m.workerBusy{return "A Mac dolgozik"}
  if m.sourceRecovery != nil && (m.stage == .sources || m.stage == .processing){return "Az import folytatható"}
  if m.stage == .sources && m.legacyURL != nil && !m.basket.edited {return "Új vágás külön projektben"}
  if m.stage == .sources && m.basket.edited {
   return m.needsSourceCopy ? "Új vágás külön projektben":"Importálásra váró fájlok"
  }
  if m.legacyURL != nil{
   if m.stage == .details{return m.haul?.sheet?.edited == true ? "Helyi adatlap mentve":"YouTube-adatlap"}
   return m.stage == .publish ? "YouTube · külön jóváhagyások" : "Korábbi projekt · csak olvasható"
  }
  if m.resumableExport != nil{return "A legutóbbi 4K-próba félbemaradt"}
  if m.stage == .review,m.activeRevision != nil{return "Nézd át az előzetest és a feliratot"}
  if (m.stage == .sources || m.stage == .processing),m.project != nil {
   switch m.preparation.next {
   case .needAudio:return "A felvételeken nincs használható hangsáv"
   case .oneAudible:return "Egyetlen videón van hang"
   case .process:return m.preparation.videos==0 || m.activeRevision != nil ? "A helyi képek készen állnak" : "Indíthatod a feldolgozást"
   case .chooseCamera:return "Válassz képet és főhangot"
   case .verifyPrices:return "Ellenőrizd a fizetett árakat"
   case .retryPhotos:return "A képekről nem sikerült szöveget beolvasni"
   case .selectFiles:return m.preparation.importFailed ? "Az import félbemaradt":"Válogasd össze a fájlokat"
   case .addVideo:return "Adj hozzá videót a felirathoz"
   case .preview:return "Az előzetes megtekinthető"
   case .start:return "A válogatás még nincs importálva"
   case .restore:return "Az import folytatható"
   case .running:return "A Mac dolgozik"
   }
  }
  if m.currentBrandMaster != nil{return "Arculatos 4K próba elkészült"}
  if m.currentBrandReview != nil{return "Arculatos előzetes elkészült"}
  if m.activeRevision != nil{return "Technikai próba elkészült"}
  return m.project == nil ? "Hozz létre egy projektet" : "Következő lépés"
 }
 var footerDetail:String{
  if m.busy || m.workerBusy{return "A háttérfolyamat az ablak bezárásakor is folytatódhat."}
  if m.stage == .review,m.legacyURL==nil,m.activeRevision != nil{
   return m.preparation.photos>0 ? "Kattints egy mondatra a javításhoz. Az árkártyákhoz ellenőrizd a blokkot." : "A feliratsorra kattintva javíthatod a szöveget vagy kivághatod a mondatot."
  }
  if m.sourceRecovery != nil && (m.stage == .sources || m.stage == .processing){
   return "A már ellenőrzött fájlokat megtartjuk. Csak a hiányzókat kell újra kiválasztani."
  }
  if m.stage == .sources && (m.needsSourceCopy || m.basket.edited) {
   if m.needsSourceCopy && m.basket.videoCount==0{return "Az új projekthez jelölj ki legalább egy videót."}
   if m.needsSourceCopy{return m.preferences.autoPrepare ? "A kijelölt fájlokat külön projektben másolom és dolgozom fel. Az eredeti projekt megmarad." : "A kijelölt fájlok külön projektbe kerülnek. A feldolgozást később indíthatod."}
   return m.preferences.autoPrepare ? "Csak indítás után másolok és dolgozom fel. A kijelölést addig módosíthatod." : "Most csak ellenőrzött másolat készül. A feldolgozást később indíthatod."
  }
  if m.legacyURL==nil,m.resumableExport==nil,(m.stage == .sources || m.stage == .processing) {
   switch m.preparation.next {
   case .needAudio:return "A magyar felirathoz adj hozzá egy videót, amelyen hallatszik a beszéd."
   case .oneAudible:return "Készíthetsz előzetest csak ebből a videóból. A többi felvétel megmarad."
   case .process:return m.sourcePlan
   case .chooseCamera:return "Több fájlt találtam. A főhang kiválasztása után készül felirat. A klipeket nem fűzöm össze."
   case .verifyPrices:return "Az árkártyához a kedvezmény utáni árat és a hozzá tartozó jelenetet is jóvá kell hagynod."
   case .retryPhotos:return "Próbáld újra az olvasást vagy adj hozzá élesebb fotót. A videó külön ellenőrizhető."
   case .selectFiles:return "A Hozzáadás gombbal vagy behúzással válogathatsz. A feldolgozás külön indul."
   case .preview:return "A szünetekről és az árkártyákról az Előzetes lapon dönthetsz. Nincs feltöltés."
   case .start:return "Ellenőrizd a pipákat, majd a Felvételek lapon indítsd el az importot."
   default:break
   }
  }
  if m.legacyURL != nil{
   if m.stage == .details{return "A következő lépésben ellenőrizheted a csatornát és a fájlokat. Feltöltés nem indul."}
   return "Az eredeti videó és korábbi változatai megmaradnak."
  }
  if m.resumableExport != nil{return "A korábbi fájlok megmaradtak. A Feldolgozás lépésben folytathatod a próbát."}
  return "Az eredetiket nem módosítjuk. Éles feltöltés nem indul."
 }
 @ViewBuilder var primary:some View{
  if m.stage == .sources,m.needsSourceCopy,m.basket.edited || (m.legacyURL != nil && !m.basket.items.isEmpty) {
   Button(m.preferences.autoPrepare ? "Új projekt és feldolgozás" : "Új projekt és importálás"){m.startSelection()}
    .help("A kijelölt nyersanyag külön projektbe kerül. Az eredeti projekt és a kész videó változatlan.")
    .disabled(m.isWorking || m.scanningFiles || m.basket.videoCount==0)
    .accessibilityIdentifier("source-create-selection")
  }else if m.legacyURL != nil{
   if m.stage == .publish{Button("Vissza az előzeteshez"){m.stage = .review}}
   else{Button(m.stage == .review ? "YouTube-adatlap" : m.stage == .details ? "Közzététel ellenőrzése":"Előzetes megtekintése"){m.stage=m.stage == .review ? .details : m.stage == .details ? .publish : .review}}
  }else if m.project==nil{Button("Új üres projekt"){m.creating=true}}
  else if m.stage == .sources{
   if m.sourceRecovery != nil && m.selections.isEmpty {
    Button("Kijelölés visszaállítása"){m.recoverSelection()}.disabled(m.scanningFiles || m.isWorking)
     .accessibilityIdentifier("source-restore")
   }else if m.selections.isEmpty && !(m.project?.assets.isEmpty ?? true){
    ProcessingNext(model:m)
   }else if m.selections.isEmpty{
    Button("Fájlok hozzáadása…"){m.choose()}.disabled(m.scanningFiles || m.isWorking)
   }else{
    Button(m.preferences.autoPrepare ? "Importálás és feldolgozás" : "Csak importálás"){m.importSelected()}
     .accessibilityIdentifier("source-start").disabled(m.isWorking || m.scanningFiles)
   }
  }
  else if m.stage == .processing,m.sourceRecovery != nil,!m.isWorking {
   Button("Félbemaradt import áttekintése"){m.stage = .sources}
  }
  else if m.stage == .processing,let j=m.resumableExport,let p=m.project,let revision=j.exportRevision{
   let branded=j.kind=="brand-master-trial"
   Button(branded ? "Arculatos 4K-próba folytatása" : "4K-próba folytatása"){
    m.launch([j.kind,p.id,String(revision)]+(branded ? ["resume"] : [])+["--resume-job",j.id]){_ in}
   }.disabled(m.isWorking)
  }
  else if m.stage == .processing{ProcessingNext(model:m)}
  else if m.stage == .review,let r=m.activeRevision{
   if (49...79).contains(r.duration) && m.currentBrandReview==nil{Button("Arculatos előzetes elkészítése"){m.renderBrandReview()}.disabled(m.isWorking)}
   else{Button("YouTube-adatlap"){m.stage = .details}}
  }
  else if m.stage == .details,m.activeRevision != nil{if m.localPackage==nil{Button("Helyi adatlap előkészítése"){m.preparePackage()}.disabled(m.busy)}else if m.packageNeedsBrandAlignment{Button("Adatlap igazítása"){m.alignPackageBrand()}.disabled(m.isWorking)}else if m.localPackage?.images.contains(where:{$0.kind=="brand"}) != true{Button("Arculati indexképek készítése"){m.prepareVisuals()}.disabled(m.isWorking)}else{Button("Adatlap szerkesztése"){m.editingPackage=true}.disabled(m.isWorking)}}
  else if m.stage == .publish{Button("Vissza az adatlaphoz"){m.stage = .details}}
  else{Button("Vissza a felvételekhez"){m.stage = .sources}}
 }
}
private extension Notification.Name { static let studioSettings=Notification.Name("Studio2.openSettings") }
#if !STUDIO_SOURCE_TEST
@main struct Studio2:App{
 var body:some Scene{Window("Szimi Studio 2 · fejlesztői változat",id:"main"){StudioView().preferredColorScheme(.light)
    .onAppear {
     if let icon = StudioView.logo { NSApplication.shared.applicationIconImage = icon }
    }}.defaultSize(width:1280,height:820)
  .commands{CommandGroup(replacing:.appSettings){
   Button("Beállítások…"){NotificationCenter.default.post(name:.studioSettings,object:nil)}.keyboardShortcut(",",modifiers:.command)
  }}
 }
}
#endif

enum StudioDate {
 static let locale = Locale(identifier:"hu_HU")
 // Calendar days in project keys must never shift with the user's time zone.
 static func day(_ key:String)->String {
  guard key.range(of:#"^[0-9]{4}-[0-9]{2}-[0-9]{2}$"#,options:.regularExpression) != nil else{return key}
  return key.replacingOccurrences(of:"-",with:". ")+"."
 }
 static func title(_ text:String)->String {
  let key=String(text.prefix(10))
  guard text == key || text.dropFirst(10).hasPrefix(" · ") else{return text}
  return day(key)+String(text.dropFirst(10))
 }
 static func display(_ date:Date, time:Bool=true, seconds:Bool=false)->String {
  let f=DateFormatter()
  f.locale=locale
  f.calendar=Calendar(identifier:.gregorian)
  f.timeZone = .current
  f.dateFormat = "yyyy. MM. dd." + (time ? (seconds ? " HH:mm:ss":" HH:mm"):"")
  return f.string(from:date)
 }
}
