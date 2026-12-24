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
 init(initialKind:String) {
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
 @Published private(set) var recoverableCount=0
 @Published var camera:ICCameraDevice?
 private let browser=ICDeviceBrowser()
 private var queue:[Item]=[]
 private var active:Item?
 private var destination:URL?
 private var copied:[URL]=[]
 private var completion:(([URL])->Void)?
 func start(){browser.delegate=self;browser.browsedDeviceTypeMask=ICDeviceTypeMask(rawValue:ICDeviceTypeMask.camera.rawValue | ICDeviceLocationTypeMask.local.rawValue)!;browser.start()}
 func stop(){guard !downloading else{return};let c=camera;camera=nil;c?.requestCloseSession();items=[];selection=[];browser.stop();devices=[]}
 func connect(_ device:ICCameraDevice){if camera === device{return};camera?.requestCloseSession();items=[];selection=[];camera=device;device.delegate=self;status="A telefon tartalmának beolvasása. Oldd fel, és ha kéri, engedélyezd a hozzáférést.";device.requestOpenSession()}
 func deviceBrowser(_ browser:ICDeviceBrowser,didAdd device:ICDevice,moreComing:Bool){if let c=device as? ICCameraDevice, !devices.contains(where:{$0===c}){devices.append(c);status="Válaszd ki az eszközt."}}
 func deviceBrowser(_ browser:ICDeviceBrowser,didRemove device:ICDevice,moreGoing:Bool){devices.removeAll{$0===device};didRemove(device)}
 func didRemove(_ device:ICDevice){if camera===device{camera=nil;items=[];selection=[];fail("Az eszközt leválasztották. A már letöltött fájlok a helyi mappában megmaradtak.")}}
 func device(_ device:ICDevice,didOpenSessionWithError error:Error?){if let error,camera===device{status="Nem nyitható meg: "+error.localizedDescription}}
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
 func cameraDeviceDidEnableAccessRestriction(_ device:ICDevice){if camera===device{status="A telefon zárolva van. Oldd fel a folytatáshoz."}}
 private func update(_ c:ICCameraDevice){
  guard camera===c,!downloading else{return}
  let old=Dictionary(items.map{(ObjectIdentifier($0.file),$0.id)},uniquingKeysWith:{first,_ in first})
  items=(c.mediaFiles ?? []).compactMap{item in
   guard let f=item as? ICCameraFile,let name=f.originalFilename ?? f.name,let category=MediaFilter.category(name),f.fileSize>0 else{return nil}
   return Item(id:old[ObjectIdentifier(f)] ?? UUID(),file:f,name:name,date:f.creationDate,bytes:f.fileSize,category:category)
  }.sorted{($0.date ?? .distantPast)>($1.date ?? .distantPast)}
  status=items.isEmpty ? "Még nincs elérhető fájl. Ellenőrizd a feloldást és a kábelt.":"Jelöld ki a projekthez tartozó felvételeket és blokkfotókat."
 }
 func transfer(to folder:URL,onComplete:@escaping([URL])->Void){
  guard !downloading,camera != nil else{return}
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
   try FileManager.default.createDirectory(at:folder,withIntermediateDirectories:true)
   let free=(try folder.resourceValues(forKeys:[.volumeAvailableCapacityForImportantUsageKey])).volumeAvailableCapacityForImportantUsage ?? 0
   guard free>budget else{status="Nincs elég szabad hely a letöltéshez és ellenőrzött másolathoz.";return}
  }catch{status=error.localizedDescription;return}
  // Every attempt has its own staging tree, even when the device item IDs
  // are reused. Earlier verified downloads remain intact after disconnect.
  let attempt=folder.appendingPathComponent("attempt-"+UUID().uuidString,isDirectory:true)
  do{try FileManager.default.createDirectory(at:attempt,withIntermediateDirectories:false)}catch{status=error.localizedDescription;return}
  destination=attempt;completion=onComplete;copied=[];recoverableCount=0;downloading=true;next()
 }
 private func next(){
  guard let c=camera,let folder=destination else{fail("Nincs kapcsolat.");return}
  guard !queue.isEmpty else{downloading=false;fraction=1;status="Letöltés kész. Az eredeti fájlok a telefonon maradtak.";let done=completion;completion=nil;recoverableCount=0;done?(copied);return}
  let item=queue.removeFirst();active=item;fraction=0
  let safe=URL(fileURLWithPath:item.name).lastPathComponent
  let dir=folder.appendingPathComponent(item.id.uuidString,isDirectory:true)
  do{try FileManager.default.createDirectory(at:dir,withIntermediateDirectories:false)}catch{fail(error.localizedDescription);return}
  status="Letöltés: "+safe
  c.requestDownloadFile(item.file,options:[.downloadsDirectoryURL:dir,.saveAsFilename:safe,.overwrite:false,.deleteAfterSuccessfulDownload:false],downloadDelegate:self,didDownloadSelector:#selector(downloaded(_:error:options:contextInfo:)),contextInfo:nil)
 }
 @objc private func downloaded(_ file:ICCameraFile,error:Error?,options:[String:Any],contextInfo:UnsafeMutableRawPointer?){
  guard downloading,let item=active,item.file===file,let folder=destination else{return}
  if let error{fail(error.localizedDescription);return}
  let dir=folder.appendingPathComponent(item.id.uuidString,isDirectory:true)
  let name=(options["ICSavedFilename"] as? String) ?? URL(fileURLWithPath:item.name).lastPathComponent
  guard name==URL(fileURLWithPath:name).lastPathComponent else{fail("Érvénytelen fájlnév.");return}
  let url=dir.appendingPathComponent(name)
  guard let v=try? url.resourceValues(forKeys:[.isRegularFileKey,.fileSizeKey,.isSymbolicLinkKey]),v.isRegularFile==true,v.isSymbolicLink != true,Int64(v.fileSize ?? -1)==item.bytes else{fail("A letöltött fájl mérete eltér. Újrapróbálás szükséges.");return}
  copied.append(url);active=nil;next()
 }
 func didReceiveDownloadProgress(for file:ICCameraFile,downloadedBytes:off_t,maxBytes:off_t){if maxBytes>0{fraction=min(1,max(0,Double(downloadedBytes)/Double(maxBytes)))}}
 func recoverDownloaded(_ handler:([URL])->Void){
  guard !downloading,!copied.isEmpty else{return}
  let local=copied;copied=[];recoverableCount=0
  handler(local)
 }
 private func fail(_ message:String){downloading=false;active=nil;queue=[];completion=nil;recoverableCount=copied.count;status=message}
}

struct DeviceImportView: View {
    @StateObject private var model: DeviceImport
    let folder: URL
    let onImport: ([URL]) -> Void
    let onClose: () -> Void

    init(folder: URL, initialKind: String = "all", onImport: @escaping ([URL]) -> Void, onClose: @escaping () -> Void) {
        self.folder = folder
        self.onImport = onImport
        self.onClose = onClose
        _model = StateObject(wrappedValue: DeviceImport(initialKind: initialKind))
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
        }.disabled(model.downloading)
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
                if let date = item.date { Text(date, style: .date).foregroundStyle(.secondary) }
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
        }.disabled(model.downloading)
    }

    var body: some View {
        let ids = model.visibleIDs
        VStack(alignment: .leading, spacing: 12) {
            Label("Importálás USB-kábelen", systemImage: "cable.connector").font(.title2.bold())
            Text("Közvetlen másolás a Macre, iCloud nélkül. Az eredetik az eszközön maradnak.")
                .font(.callout).foregroundStyle(.secondary)
            if !model.devices.isEmpty {
                ScrollView(.horizontal) {
                    HStack {
                        ForEach(model.devices, id: \.self) { camera in
                            Button((model.camera === camera ? "✓ " : "") + (camera.name ?? "Csatlakoztatott kamera")) {
                                model.connect(camera)
                            }.disabled(model.downloading)
                        }
                    }
                }.fixedSize(horizontal: false, vertical: true)
            }
            Text(model.status).font(.callout).lineLimit(3).truncationMode(.middle).help(model.status)
            filters
            if !model.items.isEmpty { catalog(model.visible, ids: ids) }
            if model.downloading { ProgressView(value: model.fraction) }
            if !model.downloading && model.recoverableCount > 0 {
                Text("\(model.recoverableCount) fájl a megszakítás előtt megérkezett. Ezeket külön is importálhatod.")
                    .foregroundStyle(.secondary)
                Button("Már letöltött fájlok importálása") {
                    model.recoverDownloaded { urls in model.stop(); onImport(urls) }
                }
            }
            Divider()
            HStack {
                Button("Bezárás") { model.stop(); onClose() }.keyboardShortcut(.cancelAction).disabled(model.downloading)
                Spacer()
                Button("Kijelölt fájlok átmásolása") {
                    model.transfer(to: folder) { urls in model.stop(); onImport(urls) }
                }.buttonStyle(.borderedProminent)
                    .disabled(model.downloading || model.selection.isEmpty || !model.selection.isSubset(of: ids))
            }
        }
        .padding(20).frame(width: 660).background(StudioPalette.canvas).tint(StudioPalette.rose)
        .onAppear { model.start() }.onDisappear { model.stop() }
        .interactiveDismissDisabled(model.downloading)
    }
}
