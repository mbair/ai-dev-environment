import SwiftUI
import ImageCaptureCore
import AppKit

// USB-only catalog. Never deletes from, renames, or writes to the device.
final class DeviceImport:NSObject,ObservableObject,ICDeviceBrowserDelegate,ICCameraDeviceDelegate,ICCameraDeviceDownloadDelegate {
 struct Item:Identifiable {
  let id:UUID;let file:ICCameraFile;let name:String;let date:Date?;let bytes:Int64
 }
 @Published var devices:[ICCameraDevice]=[]
 @Published var items:[Item]=[]
 @Published var selection:Set<UUID>=[]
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
 private let allowed:Set<String>=["mov","mp4","m4v","mts","jpg","jpeg","png","heic","heif"]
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
  let old=items
  items=(c.mediaFiles ?? []).compactMap{item in
   guard let f=item as? ICCameraFile,let name=f.originalFilename ?? f.name,allowed.contains(URL(fileURLWithPath:name).pathExtension.lowercased()),f.fileSize>0 else{return nil}
   return old.first{$0.file===f} ?? Item(id:UUID(),file:f,name:name,date:f.creationDate,bytes:f.fileSize)
  }.sorted{($0.date ?? .distantPast)>($1.date ?? .distantPast)}
  selection=selection.intersection(Set(items.map(\.id)))
  status=items.isEmpty ? "Még nincs elérhető fájl. Ellenőrizd a feloldást és a kábelt.":"Jelöld ki a projekthez tartozó felvételeket és blokkfotókat."
 }
 func transfer(to folder:URL,onComplete:@escaping([URL])->Void){
  guard !downloading,camera != nil else{return}
  queue=items.filter{selection.contains($0.id)};guard !queue.isEmpty else{return}
  let bytes=queue.reduce(Int64(0)){$0+$1.bytes}
  do{
   try FileManager.default.createDirectory(at:folder,withIntermediateDirectories:true)
   let free=(try folder.resourceValues(forKeys:[.volumeAvailableCapacityForImportantUsageKey])).volumeAvailableCapacityForImportantUsage ?? 0
   guard free>bytes*3+2_000_000_000 else{status="Nincs elég szabad hely a letöltéshez és ellenőrzött másolathoz.";return}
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

struct DeviceImportView:View {
 @StateObject private var model=DeviceImport()
 let folder:URL
 let onImport:([URL])->Void
 let onClose:()->Void
 var body:some View {
  VStack(alignment:.leading,spacing:16){
   Text("Importálás USB-kábelen").font(.title2.bold())
   Text("A kiválasztott fájlokat a Mac helyi tárhelyére másoljuk. iCloud nem szükséges, semmi nem törlődik a telefonról.").foregroundStyle(.secondary)
   Text(model.status).font(.callout)
   ForEach(model.devices,id:\.self){c in Button((model.camera===c ? "✓ ":"")+(c.name ?? "Csatlakoztatott kamera")){model.connect(c)}.disabled(model.downloading)}
   if !model.items.isEmpty{
    List(model.items){a in Toggle(isOn:Binding(get:{model.selection.contains(a.id)},set:{yes in if yes{model.selection.insert(a.id)}else{model.selection.remove(a.id)}})){
     HStack{Text(a.name);Spacer();if let d=a.date{Text(d,style:.date).foregroundStyle(.secondary)};Text(ByteCountFormatter.string(fromByteCount:a.bytes,countStyle:.file)).foregroundStyle(.secondary)}
    }}.scrollContentBackground(.hidden).background(StudioPalette.paper).frame(minHeight:200).disabled(model.downloading)
    Text("Kijelölve: \(model.selection.count) fájl").font(.callout)
   }
   if model.downloading{ProgressView(value:model.fraction)}
   if !model.downloading && model.recoverableCount>0{
    Text("A megszakítás előtt \(model.recoverableCount) fájl teljes letöltése sikerült. Ezeket külön ellenőrzéssel importálhatod; a többi fájl még nincs helyben.").foregroundStyle(.secondary)
    Button("Már letöltött fájlok importálása"){model.recoverDownloaded{urls in model.stop();onImport(urls)}}.buttonStyle(.bordered)
   }
   HStack{Button("Bezárás"){model.stop();onClose()}.disabled(model.downloading);Spacer();Button("Kijelölt fájlok átmásolása"){model.transfer(to:folder){urls in model.stop();onImport(urls)}}.buttonStyle(.borderedProminent).disabled(model.selection.isEmpty || model.downloading)}
  }.padding(24).frame(width:660).frame(minHeight:320).background(StudioPalette.canvas).onAppear{model.start()}.onDisappear{model.stop()}.interactiveDismissDisabled(model.downloading)
 }
}
