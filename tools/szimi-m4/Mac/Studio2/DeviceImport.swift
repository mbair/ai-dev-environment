import SwiftUI
import ImageCaptureCore
import AppKit

// USB-only catalog. Never deletes from, renames, or writes to the device.
final class DeviceImport:NSObject,ObservableObject,ICDeviceBrowserDelegate,ICCameraDeviceDelegate,ICCameraDeviceDownloadDelegate {
 struct Item:Identifiable {
  let id:UUID;let file:ICCameraFile;let name:String;let date:Date?;let bytes:Int64;let category:String
 }
 @Published var devices:[ICCameraDevice]=[]
 @Published var items:[Item]=[] { didSet { filterCatalog() } }
 @Published var kind:String { didSet { filterCatalog() } }
 @Published var search="" { didSet { filterCatalog() } }
 private(set) var visible:[Item]=[]
 private(set) var visibleIDs=Set<UUID>()
 private var query:String { search.trimmingCharacters(in:.whitespacesAndNewlines) }
 init(initialKind:String,folder:URL) {
  self.staging=USBStaging(session:folder)
  self.kind=initialKind
  super.init()
 }
 private func filterCatalog() {
  let term=query
  visible=items.filter{ MediaFilter.matches($0.name,category:$0.category,kind:kind,query:term) }
  visibleIDs=Set(visible.map(\.id))
  if !selection.isSubset(of:visibleIDs) { selection.formIntersection(visibleIDs) } else { updateBytes() }
 }
 @Published var selection:Set<UUID>=[] { didSet { updateBytes() } }
 private(set) var chosenBytes:Int64=0
 private func updateBytes(){
  chosenBytes=0
  for item in visible where selection.contains(item.id) {
   guard item.bytes > 0,chosenBytes <= Int64.max-item.bytes else{chosenBytes=Int64.max;return}
   chosenBytes += item.bytes
  }
 }
 @Published var status="Csatlakoztasd és oldd fel a telefont."
 @Published var downloading=false
 @Published var fraction=0.0
 private let staging:USBStaging
 private var request=USBRequestToken()
 private var catalogGeneration=UUID()
 @Published private(set) var batches:[USBStaging.Batch]=[]
 @Published private(set) var recovering=false
 var busy:Bool {downloading || recovering}
 private func reloadBatches(){
  let generation=UUID();catalogGeneration=generation
  let storage=staging
  Task { @MainActor [weak self] in
   let list=await Task.detached(priority:.utility){storage.list()}.value
   guard let self,self.catalogGeneration==generation else{return}
   self.batches=list
  }
 }
 @Published var camera:ICCameraDevice?
 private let browser=ICDeviceBrowser()
 private var queue:[Item]=[]
 private var active:Item?
 private var destination:URL?
 private var copied:[URL]=[]
 private var completion:(([URL])->Void)?
 func start(){reloadBatches();browser.delegate=self;browser.browsedDeviceTypeMask=ICDeviceTypeMask(rawValue:ICDeviceTypeMask.camera.rawValue | ICDeviceLocationTypeMask.local.rawValue)!;browser.start()}
 func stop(){guard !busy else{return};request.cancel();catalogGeneration=UUID();let c=camera;camera=nil;c?.requestCloseSession();items=[];selection=[];browser.stop();devices=[]}
 func connect(_ device:ICCameraDevice){if busy || camera === device{return};let prior=camera;camera=nil;prior?.requestCloseSession();items=[];selection=[];camera=device;device.delegate=self;status="A telefon tartalmának beolvasása. Oldd fel, és ha kéri, engedélyezd a hozzáférést.";device.requestOpenSession()}
 func deviceBrowser(_ browser:ICDeviceBrowser,didAdd device:ICDevice,moreComing:Bool){if let c=device as? ICCameraDevice, !devices.contains(where:{$0===c}){devices.append(c);status="Válaszd ki az eszközt."}}
 func deviceBrowser(_ browser:ICDeviceBrowser,didRemove device:ICDevice,moreGoing:Bool){devices.removeAll{$0===device};didRemove(device)}
 func didRemove(_ device:ICDevice){if camera===device{camera=nil;items=[];selection=[];fail("Az eszközt leválasztották. A már letöltött fájlok a helyi mappában megmaradtak.")}}
 func device(_ device:ICDevice,didOpenSessionWithError error:Error?){if let error,camera===device{camera=nil;items=[];fail("Nem nyitható meg: "+error.localizedDescription)}}
 func device(_ device:ICDevice,didCloseSessionWithError error:Error?){if camera===device{camera=nil;items=[];selection=[];fail("Az eszközkapcsolat lezárult.")}}
 func deviceDidBecomeReady(withCompleteContentCatalog device:ICCameraDevice){update(device)}
 func cameraDevice(_ camera:ICCameraDevice,didAdd items:[ICCameraItem]){update(camera)}
 func cameraDevice(_ camera:ICCameraDevice,didRemove items:[ICCameraItem]){update(camera)}
 func cameraDevice(_ camera:ICCameraDevice,didRenameItems items:[ICCameraItem]){update(camera)}
 func cameraDevice(_ camera:ICCameraDevice,didReceiveThumbnail thumbnail:CGImage?,for item:ICCameraItem,error:Error?){}
 func cameraDevice(_ camera:ICCameraDevice,didReceiveMetadata metadata:[AnyHashable:Any]?,for item:ICCameraItem,error:Error?){}
 func cameraDeviceDidChangeCapability(_ camera:ICCameraDevice){}
 func cameraDevice(_ camera:ICCameraDevice,didReceivePTPEvent eventData:Data){}
 func cameraDeviceDidRemoveAccessRestriction(_ device:ICDevice){if let c=device as? ICCameraDevice{update(c)}}
 func cameraDeviceDidEnableAccessRestriction(_ device:ICDevice){if camera===device{items=[];fail("A telefon zárolva van. Oldd fel a folytatáshoz.")}}
 private func update(_ c:ICCameraDevice){
  guard camera===c,!downloading else{return}
  let old=Dictionary(items.map{(ObjectIdentifier($0.file),$0.id)},uniquingKeysWith:{first,_ in first})
  items=(c.mediaFiles ?? []).compactMap{item in
   guard let f=item as? ICCameraFile,let name=f.originalFilename ?? f.name,let category=MediaFilter.category(name),f.fileSize>0 else{return nil}
   return Item(id:old[ObjectIdentifier(f)] ?? UUID(),file:f,name:name,date:f.creationDate,bytes:f.fileSize,category:category)
  }.sorted{($0.date ?? .distantPast)>($1.date ?? .distantPast)}
  status=items.isEmpty ? "Még nincs elérhető fájl. Ellenőrizd a feloldást és a kábelt.":"Jelöld ki a projekthez tartozó felvételeket és blokkfotókat."
 }
 func transfer(onComplete:@escaping([URL])->Void){
  guard !busy,camera != nil else{return}
  // Recheck the live catalog immediately before transfer. A button from an
  // earlier filter or a refreshed device list must never import hidden files.
  let term=query
  queue=items.filter{selection.contains($0.id) && MediaFilter.matches($0.name,category:$0.category,kind:kind,query:term)}
  guard !queue.isEmpty,queue.count==selection.count else{
   status="A lista megváltozott. Ellenőrizd a kijelölt fájlokat.";queue=[];return
  }
  updateBytes()
  guard let budget=MediaFilter.transferBudget(bytes:chosenBytes) else{
   status="A fájlméret nem ellenőrizhető. Válassz kevesebb fájlt.";queue=[];return
  }
  do{
   let project=staging.session.deletingLastPathComponent().deletingLastPathComponent()
   let free=(try project.resourceValues(forKeys:[.volumeAvailableCapacityForImportantUsageKey])).volumeAvailableCapacityForImportantUsage ?? 0
   guard free>budget else{status="Nincs elég szabad hely a letöltéshez és ellenőrzött másolathoz.";return}
   destination=try staging.begin()
  }catch{status="Az USB-másolatok mappája nem érhető el. Ellenőrizd a tárhelyet és a hozzáférést.";return}
  completion=onComplete;copied=[];downloading=true;next()
 }
 private func next(){
  guard let c=camera,let folder=destination else{fail("Nincs kapcsolat.");return}
  guard !queue.isEmpty else{downloading=false;fraction=1;status="Letöltés kész. Az eredeti fájlok a telefonon maradtak.";let done=completion;completion=nil;destination=nil;done?(copied);return}
  let item=queue.removeFirst();active=item;fraction=0
  let safe=URL(fileURLWithPath:item.name).lastPathComponent
  let dir=folder.appendingPathComponent(item.id.uuidString,isDirectory:true)
  do{try FileManager.default.createDirectory(at:dir,withIntermediateDirectories:false)}catch{fail(error.localizedDescription);return}
  status="Másolás · \(copied.count + 1)/\(copied.count + 1 + queue.count) · "+safe
  c.requestDownloadFile(item.file,options:[.downloadsDirectoryURL:dir,.saveAsFilename:safe,.overwrite:false,.deleteAfterSuccessfulDownload:false],downloadDelegate:self,didDownloadSelector:#selector(downloaded(_:error:options:contextInfo:)),contextInfo:request.begin())
 }
 @objc private func downloaded(_ file:ICCameraFile,error:Error?,options:[String:Any],contextInfo:UnsafeMutableRawPointer?){
  guard downloading,let item=active,item.file===file,let folder=destination,request.consume(contextInfo) else{return}
  if let error{fail(error.localizedDescription);return}
  let dir=folder.appendingPathComponent(item.id.uuidString,isDirectory:true)
  let name=(options["ICSavedFilename"] as? String) ?? item.name
  guard name==item.name,MediaFilter.category(name)==item.category else{fail("Eltérő fájlnév érkezett. Ellenőrizd a kiválasztást.");return}
  let url=dir.appendingPathComponent(name)
  let storage=staging,position=copied.count+1,total=position+queue.count,bytes=item.bytes
  active=nil
  status="Helyi másolat ellenőrzése · "+name
  Task { @MainActor [weak self] in
   let success=await Task.detached(priority:.userInitiated){
    do{try storage.record(url,bytes:bytes,position:position,total:total);return true}catch{return false}
   }.value
   guard let self else{return}
   // Disconnection can race the off-main checksum. A finished receipt is
   // recoverable but cannot complete or advance a newer transfer.
   guard self.downloading,self.destination==folder else{self.reloadBatches();return}
   guard success else{self.fail("Nem sikerült ellenőrizni a másolatot. Az eredeti megmaradt. Próbáld újra.");return}
   self.copied.append(url);self.next()
  }
 }
 func didReceiveDownloadProgress(for file:ICCameraFile,downloadedBytes:off_t,maxBytes:off_t){
  if downloading,active?.file===file,maxBytes>0{fraction=min(1,max(0,Double(downloadedBytes)/Double(maxBytes)))}
 }
 func recoverDownloaded(_ batch:USBStaging.Batch,_ handler:@escaping([URL])->Void){
  guard !busy else{return}
  recovering=true
  let storage=staging
  Task { @MainActor [weak self] in
   let local=await Task.detached(priority:.userInitiated){try? storage.recover(batch)}.value
   guard let self else{return}
   self.recovering=false
   guard let local else{
    self.status="A mentett másolat hiányzik vagy megváltozott. Nem jelöltem ki fájlt. Másold át újra az eszközről."
    self.reloadBatches()
    return
   }
   handler(local)
  }
 }
 private func fail(_ message:String){
  request.cancel();downloading=false;destination=nil;active=nil;queue=[];completion=nil;status=message
  reloadBatches()
 }
}

struct DeviceImportView: View {
    @StateObject private var model: DeviceImport
    let onImport: ([URL]) -> Void
    let onClose: () -> Void

    init(folder: URL, initialKind: String = "all", onImport: @escaping ([URL]) -> Void, onClose: @escaping () -> Void) {
        self.onImport = onImport
        self.onClose = onClose
        _model = StateObject(wrappedValue: DeviceImport(initialKind: initialKind, folder: folder))
    }

    private var filters: some View {
        HStack(spacing: 12) {
            Picker("Fájltípus", selection: $model.kind) {
                Text("Mind").tag("all")
                Text("Videók").tag("video")
                Text("Fotók").tag("photo")
            }.pickerStyle(.segmented).labelsHidden().frame(width: 262)
            HStack(spacing: 6) {
                Image(systemName: "magnifyingglass").foregroundStyle(.secondary)
                TextField("Keresés fájlnév alapján", text: $model.search).textFieldStyle(.plain)
                if !model.search.isEmpty {
                    Button { model.search = "" } label: { Image(systemName: "xmark.circle.fill") }
                        .buttonStyle(.plain).accessibilityLabel("Keresés törlése")
                }
            }
            .padding(.horizontal, 10).padding(.vertical, 7)
            .background(StudioPalette.paper, in: RoundedRectangle(cornerRadius: 8))
        }.disabled(model.busy)
    }

    private func row(_ item: DeviceImport.Item) -> some View {
        Toggle(isOn: Binding(get: { model.selection.contains(item.id) }, set: { chosen in
            if chosen { model.selection.insert(item.id) } else { model.selection.remove(item.id) }
        })) {
            HStack(spacing: 8) {
                Image(systemName: item.category == "video" ? "film" : "photo")
                    .foregroundStyle(StudioPalette.rose).frame(width: 20)
                Text(item.name).lineLimit(1).truncationMode(.middle).help(item.name)
                Spacer()
                if let date = item.date { Text(StudioDate.display(date,time:false)).foregroundStyle(.secondary) }
                Text(ByteCountFormatter.string(fromByteCount: item.bytes, countStyle: .file))
                    .monospacedDigit().foregroundStyle(.secondary).frame(width: 91, alignment: .trailing)
            }.contentShape(Rectangle())
        }.toggleStyle(.checkbox)
    }

    private func catalog(_ visible: [DeviceImport.Item], ids: Set<UUID>) -> some View {
        VStack(spacing: 8) {
            HStack {
                Text("\(visible.count) találat · összesen \(model.items.count) fájl").font(.callout)
                Spacer()
                Button("Találatok kijelölése") { model.selection = ids }
                    .disabled(ids.isEmpty || ids == model.selection)
                Button("Kijelölés megszüntetése") { model.selection.removeAll() }
                    .disabled(model.selection.isEmpty)
            }
            List(visible) { item in row(item) }
                .scrollContentBackground(.hidden).background(StudioPalette.paper)
                .clipShape(RoundedRectangle(cornerRadius: 10)).frame(height: 228)
                .overlay {
                    if visible.isEmpty {
                        VStack(spacing: 10) {
                            Text("Nincs találat a megadott szűrőkkel.").foregroundStyle(.secondary)
                            Button("Minden fájl megjelenítése") { model.search = ""; model.kind = "all" }
                        }
                    }
                }
            HStack {
                Text("\(model.selection.count) kijelölve · " + ByteCountFormatter.string(fromByteCount: model.chosenBytes, countStyle: .file))
                    .font(.callout.weight(.medium)).monospacedDigit()
                Spacer()
                Text("A szűrésből kieső fájlok kijelölése megszűnik.").font(.caption).foregroundStyle(.secondary)
            }
        }.disabled(model.busy)
    }

    var body: some View {
        let ids = model.visibleIDs
        VStack(alignment: .leading, spacing: 12) {
            Label("Importálás USB-kábelen", systemImage: "cable.connector").font(.title2.bold())
            Text("Az eredeti a telefonon marad. A fájlméretet és a helyi másolat lenyomatát ellenőrizzük.")
                .font(.callout).foregroundStyle(.secondary)
            if !model.devices.isEmpty {
                ScrollView(.horizontal) {
                    HStack {
                        ForEach(model.devices, id: \.self) { camera in
                            Button((model.camera === camera ? "✓ " : "") + (camera.name ?? "Csatlakoztatott kamera")) {
                                model.connect(camera)
                            }.disabled(model.busy)
                        }
                    }
                }.fixedSize(horizontal: false, vertical: true)
            }
            Text(model.status).font(.callout).lineLimit(3).truncationMode(.middle).help(model.status)
            filters
            if !model.items.isEmpty { catalog(model.visible, ids: ids) }
            if model.downloading { ProgressView(value: model.fraction) }
            if model.recovering {
                ProgressView("Helyi másolatok ellenőrzése…").controlSize(.small)
            } else if !model.downloading && !model.batches.isEmpty {
                HStack {
                    Menu("Korábbi USB-másolatok") {
                        ForEach(model.batches) { batch in
                            let date = StudioDate.display(batch.date,seconds:true)
                            let label = batch.receipts.first.map { "\(date) · \(batch.receipts.count)/\($0.total) fájl · \($0.name)" } ?? date
                            Button(label) {
                                model.recoverDownloaded(batch) { urls in model.stop(); onImport(urls) }
                            }
                        }
                    }.fixedSize()
                    Text("Az ellenőrzött fájlokat a kijelöléshez adhatod, telefon nélkül is.")
                        .font(.caption).foregroundStyle(.secondary)
                }
            }
            Divider()
            HStack {
                Button("Bezárás") { model.stop(); onClose() }.keyboardShortcut(.cancelAction).disabled(model.busy)
                Spacer()
                Button("Kijelölt fájlok átmásolása") {
                    model.transfer { urls in model.stop(); onImport(urls) }
                }.buttonStyle(.borderedProminent)
                    .disabled(model.busy || model.selection.isEmpty || !model.selection.isSubset(of: ids))
            }
        }
        .padding(20).frame(width: 660).background(StudioPalette.canvas).tint(StudioPalette.rose)
        .onAppear { model.start() }.onDisappear { model.stop() }
        .interactiveDismissDisabled(model.busy)
    }
}
