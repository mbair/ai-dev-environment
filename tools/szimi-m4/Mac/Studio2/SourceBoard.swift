import SwiftUI
import Combine
import QuickLook

extension SourceSelection {
    // Filtering changes what is displayed, never what will be imported.
    func hiddenSelectedCount(in visible:[SourceMaterial])->Int {
        selected.count-visible.lazy.filter(includes).count
    }
}

private final class SourceBoardState: ObservableObject {
    @Published var query=""
    @Published var filter="all"
    @Published var folded=Set<String>()
    @Published var inspecting:URL?
    @Published var highlight=false
    @Published var duration:(videos:[SourceMaterial],summary:SourceDurationSummary)?
}

struct SourceBoard: View {
    @ObservedObject var model: StudioModel
    @StateObject private var state=SourceBoardState()
    @FocusState private var searching:Bool
    private var selection:SourceSelection {model.basket}
    private var disabled:Bool {model.scanningFiles || model.isWorking}
    private var visible:[SourceMaterial] {selection.visible(state.filter,state.query)}

    private func reveal() {
        state.query=""
        state.filter="all"
        state.folded=[]
    }
    private func badge(_ name:String,_ icon:String)->some View {
        Label(name,systemImage:icon).font(.callout.weight(.medium)).fixedSize()
    }
    private func rawDuration(_ videos:[SourceMaterial])->some View {
        let result = state.duration?.videos == videos ? state.duration?.summary : nil
        let help = result?.tooltip ?? "A kijelölt felvételek hosszát mérem. Az egyszerre készült videókat külön számoljuk."
        let icon = result?.complete == false ? "questionmark.circle" : "clock"
        return Label(result?.label ?? "Mérés…", systemImage:icon)
            .font(.callout.monospacedDigit()).lineLimit(1).fixedSize()
            .foregroundStyle(result?.complete == false ? StudioPalette.rose : Color.secondary)
            .help(help).accessibilityLabel(help).accessibilityIdentifier("source-duration")
            .task(id:videos) {
                guard let summary = await SourceDurationSummary.measure(videos.map(\.url),decoder:model.waveformTool),
                      !Task.isCancelled else {return}
                state.duration=(videos,summary)
            }
    }
    private var actions:some View {
        HStack(spacing:8) {
            Button {reveal();model.choose()} label:{Label("Hozzáadás…",systemImage:"plus")}
                .controlSize(.large).buttonStyle(.borderedProminent)
                .help("Fájlok vagy mappák hozzáadása a válogatáshoz. A másolás és a feldolgozás még nem indul el.")
                .accessibilityIdentifier("source-add")
            if model.legacyURL==nil {
                Button {reveal();model.openUSB()} label:{Label("USB…",systemImage:"cable.connector")}
                    .help("Importálás csatlakoztatott iPhone-ról vagy kameráról")
            }
            Menu {
                Picker("Hozzáadandó fájlok",selection:$model.importFilter) {
                    Text("Videók és képek").tag("all")
                    Text("Csak videók").tag("video")
                    Text("Csak képek").tag("photo")
                }
                if model.legacyURL != nil {
                    Divider()
                    Button("USB hozzáadása új projekthez…"){reveal();model.openUSB()}
                }
                Divider()
                Button("Kijelölés alaphelyzetbe"){model.basket.reset();reveal()}.disabled(!selection.canReset)
            } label:{Image(systemName:"ellipsis.circle")}.fixedSize()
             .accessibilityLabel("Hozzáadás és kijelölés beállításai")
            Spacer(minLength:2)
            Button {model.basket.undo();reveal()} label:{Label("Visszavonás",systemImage:"arrow.uturn.backward")}
                .disabled(!selection.canUndo).help("Az utolsó kijelölés vagy hozzáadás visszavonása")
                .accessibilityIdentifier("source-undo")
                .keyboardShortcut(searching || model.showSettings || model.creating || model.deviceSession != nil || state.inspecting != nil
                                   ? nil : KeyboardShortcut("z",modifiers:.command))
        }.disabled(disabled)
    }
    private var filterBar:some View {
        HStack(spacing:8) {
            Picker("Mutasd",selection:$state.filter) {
                Text("Mind").tag("all")
                Text("Videók").tag("video")
                Text("Képek").tag("photo")
                Text("Kihagyva").tag("omitted")
            }.labelsHidden().pickerStyle(.segmented).frame(maxWidth:355)
            HStack(spacing:4) {
                Image(systemName:"magnifyingglass").foregroundStyle(.secondary)
                TextField("Keresés",text:$state.query).textFieldStyle(.plain).focused($searching)
                if !state.query.isEmpty {
                    Button {state.query=""} label:{Image(systemName:"xmark.circle.fill")}
                        .buttonStyle(.plain).accessibilityLabel("Keresés törlése")
                }
            }.padding(.horizontal,7).padding(.vertical,4)
             .frame(minWidth:100,maxWidth:.infinity)
             .background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:7))
        }
    }

    private func row(_ item:SourceMaterial)->some View {
        let on=selection.includes(item)
        return HStack(spacing:9) {
            Button {model.basket.toggle([item])} label:{
                HStack(spacing:10) {
                    Image(systemName:on ? "checkmark.circle.fill":"circle")
                        .foregroundStyle(on ? StudioPalette.rose:Color.secondary).font(.title3)
                    if item.usable { SourceThumbnail(url:item.url,decoder:model.waveformTool).opacity(on ? 1:0.55) }
                    Text(item.name).fontWeight(on ? .medium:.regular).lineLimit(1).truncationMode(.middle)
                        .foregroundStyle(on ? Color.primary:Color.secondary)
                    Spacer(minLength:0)
                    if !item.usable {Text("Nem elérhető").font(.caption)}
                    else if !on {Text("Kihagyva").foregroundStyle(.secondary).font(.callout)}
                    else if let bytes=item.bytes { Text(ByteCountFormatter.string(fromByteCount:bytes,countStyle:.file))
                        .monospacedDigit().foregroundStyle(.secondary).font(.caption) }
                }.frame(minHeight:40).contentShape(Rectangle())
            }.buttonStyle(.plain).disabled(disabled || !item.usable)
             .help(on ? "Kihagyás a válogatásból. A fájl megmarad.":"Visszateszem a válogatásba")
             .accessibilityLabel(item.name).accessibilityValue(on ? (item.pending ? "Importálásra vár":"Kiválasztva"):"Kihagyva")
             .accessibilityHint("A kijelölés váltása, fájltörlés nélkül")
            Button {state.inspecting=item.url} label:{Image(systemName:"eye").frame(width:22,height:26)}
                .buttonStyle(.borderless).help("Gyorsnézet").accessibilityLabel("Gyorsnézet, "+item.name)
                .disabled(!item.usable)
        }.contextMenu {
            Button("Megmutatás a Finderben"){NSWorkspace.shared.activateFileViewerSelecting([item.url])}
            Button(on ? "Kihagyás ebből a válogatásból":"Visszateszem"){model.basket.toggle([item])}
                .disabled(disabled || !item.usable)
        }
    }
    private func group(_ name:String,_ files:[SourceMaterial])->some View {
        let count=files.filter(selection.includes).count
        let selectable=files.filter(\.usable).count
        let closed=state.folded.contains(name)
        return VStack(spacing:4) {
            HStack(spacing:6) {
                Button {
                    if closed {state.folded.remove(name)}else{state.folded.insert(name)}
                } label:{
                    HStack(spacing:8) {
                        Image(systemName:closed ? "chevron.right":"chevron.down").font(.caption).frame(width:10)
                        Text(name).font(.headline).lineLimit(1)
                        Text("\(count)/\(files.count)").font(.caption.monospacedDigit()).foregroundStyle(.secondary)
                        Spacer(minLength:1)
                    }.frame(minHeight:26).contentShape(Rectangle())
                }.buttonStyle(.plain).accessibilityValue(closed ? "Összecsukva":"Kinyitva")
                if selectable>1 {
                    Button(count==selectable ? "Összes kihagyása":"Mindet kérem"){model.basket.toggle(files)}
                        .buttonStyle(.borderless).font(.callout).disabled(disabled)
                        .help("Csak ennek a csoportnak a szűrőben látható fájljai változnak")
                }
            }
            if !closed {
                Divider()
                ForEach(files){row($0)}
            }
        }.padding(.horizontal,12).padding(.vertical,8)
         .background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:12))
         .overlay{RoundedRectangle(cornerRadius:12).strokeBorder(StudioPalette.outline)}
    }
    var body: some View {
        let videos=selection.selected.filter(\.isVideo)
        let files=visible
        let hidden=selection.hiddenSelectedCount(in:files)
        let waiting=selection.waiting.count
        let groups=Dictionary(grouping:files,by:\.section)
        var used=Set<String>()
        let names=files.map(\.section).filter{used.insert($0).inserted}
        return VStack(alignment:.leading,spacing:9) {
            actions
            if !selection.items.isEmpty {
                HStack(spacing:10) {
                    badge("\(videos.count) videó","video")
                    badge("\(selection.selected.count-videos.count) kép","photo")
                    if waiting>0 {
                        Text("\(waiting) új fájl").font(.callout.weight(.medium)).foregroundStyle(StudioPalette.rose)
                            .help("Ennyi kijelölt fájl vár még importálásra.")
                            .accessibilityLabel("\(waiting) fájl vár még importálásra")
                    }
                    Spacer(minLength:0)
                    if !videos.isEmpty {rawDuration(videos)}
                    Text(ByteCountFormatter.string(fromByteCount:selection.size,countStyle:.file))
                        .font(.callout.monospacedDigit()).foregroundStyle(.secondary)
                }
                filterBar
                if hidden>0 || files.isEmpty {
                    HStack(spacing:8) {
                        Label(hidden>0 ? "A szűrés miatt \(hidden) kijelölt fájl nem látszik." : "Nincs ilyen fájl a listában.",systemImage:"line.3.horizontal.decrease.circle")
                            .font(.callout).foregroundStyle(StudioPalette.rose)
                        Spacer(minLength:0)
                        Button("Mindet mutatom"){reveal()}
                            .accessibilityIdentifier("source-show-all")
                            .help("Az összes fájlt megmutatom. A kijelölésed megmarad.")
                    }
                }
            }
            if model.scanningFiles {HStack{ProgressView().controlSize(.small);Text("Fájlok beolvasása…")}}
            else if !model.scanMessage.isEmpty {Text(model.scanMessage).font(.callout).foregroundStyle(StudioPalette.rose)}
            if model.importFilter != "all" {
                Button(model.importFilter=="video" ? "Hozzáadáskor csak videók · Képek engedélyezése":"Hozzáadáskor csak képek · Videók engedélyezése"){model.importFilter="all"}
                    .buttonStyle(.borderless)
            }
            if selection.items.isEmpty {
                VStack(spacing:9) {
                    Image(systemName:"photo.stack").font(.largeTitle).foregroundStyle(StudioPalette.rose)
                    Text("Húzd ide a videókat és a blokkfotókat").font(.headline)
                    Text("Mappát is hozzáadhatsz. A kijelölést indítás előtt módosíthatod.").foregroundStyle(.secondary)
                }.frame(maxWidth:.infinity,minHeight:175).background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:12))
                 .overlay{RoundedRectangle(cornerRadius:12).strokeBorder(StudioPalette.rose.opacity(0.45),style:StrokeStyle(lineWidth:1,dash:[6,5]))}
            } else {
                ForEach(names,id:\.self){name in group(name,groups[name] ?? [])}
            }
        }.frame(maxWidth:.infinity,alignment:.topLeading)
         .contentShape(Rectangle())
         .overlay {if state.highlight {RoundedRectangle(cornerRadius:14).strokeBorder(StudioPalette.rose,lineWidth:2).allowsHitTesting(false)}}
         .dropDestination(for:URL.self) {urls,_ in
            guard !disabled,!urls.isEmpty,urls.allSatisfy(\.isFileURL) else{return false}
            reveal();model.addSources(urls);return true
         } isTargeted:{state.highlight=$0 && !disabled}
         .quickLookPreview($state.inspecting)
    }
}
