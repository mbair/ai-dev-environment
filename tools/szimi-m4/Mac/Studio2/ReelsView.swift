import SwiftUI
import AVKit

private struct ReelPlayer: NSViewRepresentable {
    let player: AVPlayer, fill: Bool
    func makeNSView(context:Context)->AVPlayerView {
        let v=AVPlayerView();v.controlsStyle = .none;v.player=player
        v.showsFullScreenToggleButton=false
        return v
    }
    func updateNSView(_ v:AVPlayerView,context:Context){
        v.videoGravity=fill ? .resizeAspectFill:.resizeAspect
    }
}

struct ReelsView:View {
    @StateObject private var model:ReelsModel
    let close:()->Void
    init(source:ReelSource,close:@escaping ()->Void) {
        _model=StateObject(wrappedValue:ReelsModel(source:source));self.close=close
    }
    private var accent:Color {StudioPalette.rose}
    var body:some View {
        VStack(spacing:0){
            HStack(spacing:12){
                Label("Reels",systemImage:"film.stack").font(.system(size:22,weight:.bold,design:.serif)).foregroundStyle(accent)
                Text(model.source.title+" · v"+String(model.source.version)).lineLimit(1)
                if let data=model.library {
                    Text(data.technical ? "Helyi próba":"Végleges videóból").font(.callout.weight(.medium))
                        .padding(.horizontal,9).padding(.vertical,4).background(StudioPalette.quietRose,in:Capsule())
                    Spacer()
                    Button{NSWorkspace.shared.open(URL(fileURLWithPath:data.library))}label:{
                        Label("Mappa",systemImage:"folder")
                    }.help("Minden projekt helyi Reels-mappája")
                } else {Spacer()}
                if model.changed && !model.error.isEmpty {
                    Button("Bezárás mentés nélkül…"){model.discardPrompt=true}
                    .confirmationDialog("Elveted a legutóbbi mentés utáni változtatásokat?",isPresented:$model.discardPrompt,titleVisibility:.visible) {
                        Button("Változtatások elvetése",role:.destructive,action:close)
                        Button("Vissza a vázlathoz",role:.cancel){}
                    }
                }
                Button(model.changed ? "Mentés és bezárás":"Bezárás"){
                    if model.changed {model.perform("save",then:close)} else {close()}
                }.disabled(model.busy).keyboardShortcut(.cancelAction)
            }.padding(.horizontal,18).frame(height:54).background(StudioPalette.paper)
            Divider()
            if let data=model.library {
                HStack(spacing:15){
                    sidebar(data).frame(width:242)
                    if model.output != nil || (model.section != 1 && model.clip != nil) {
                        preview.frame(width:239)
                        inspector(data).frame(maxWidth:.infinity,maxHeight:.infinity,alignment:.topLeading)
                    } else {
                        empty(data).frame(maxWidth:.infinity,maxHeight:.infinity)
                    }
                }.padding(14).disabled(model.busy)
            } else {
                Spacer()
                if model.busy { ProgressView("Részletek keresése a magyar feliratban…") }
                else {
                    Label("A részletekhez videó és magyar felirat kell",systemImage:"captions.bubble").font(.headline)
                    Text(model.error).multilineTextAlignment(.center).frame(width:530).padding()
                    Button("Újra"){model.perform("load")}
                }
                Spacer()
            }
            Divider()
            footer.padding(.horizontal,16).frame(height:58).background(StudioPalette.secondarySurface)
        }.frame(width:940,height:600).background(StudioPalette.canvas)
            .tint(accent).preferredColorScheme(.light)
            .interactiveDismissDisabled(model.busy || model.changed)
            .onAppear{if model.library==nil && !model.busy {model.perform("load")}}
            .onDisappear{model.stop()}
    }
    private func sidebar(_ data:ReelLibrary)->some View {
        VStack(alignment:.leading,spacing:10) {
            HStack {
                Text("Részletek").font(.headline)
                Spacer()
                Button{model.add()}label:{Label("Saját részlet",systemImage:"plus")}
                    .disabled(model.clips.count>=200).help("Kézi vágás az Előzetes lejátszási helyétől")
                    .accessibilityIdentifier("reel-new")
            }
            Picker("Lista",selection:Binding(get:{model.section},set:{model.changeSection($0)})){
                Text("Vázlatok").tag(0)
                Text("Kész (\(model.available.count))").tag(1)
                Text("Archív").tag(2)
            }.labelsHidden().pickerStyle(.segmented)
            ScrollView {
                LazyVStack(spacing:8) {
                    if model.section==1 {
                        ForEach(model.available){ row in
                            let current=model.isCurrent(row)
                            let label=current ? "Aktuális":"Korábbi változat"
                            listItem(row.clip,active:model.output?.id==row.id,subtitle:label+" · "+row.created,
                                     icon:current ? "checkmark.circle.fill":"clock.arrow.circlepath"){
                                model.inspect(row)
                            }
                        }
                    } else {
                        ForEach(model.clips.filter{$0.archived==(model.section==2)}){ c in
                            let exported=model.available.contains{c.matches($0.clip)}
                            let previous=model.available.contains{$0.clip.id==c.id}
                            let status=previous ? "Módosítva · új export kell":c.reason
                            listItem(c,active:c.id==model.selected,subtitle:exported ? "Exportálva":status,
                                     icon:exported ? "checkmark.circle.fill":"text.quote"){model.select(c)}
                        }
                    }
                }
            }
            if data.skipped>0 {Text("\(data.skipped) hiányos export. Ellenőrizd a mappát.").font(.caption).foregroundStyle(.secondary)}
            Text(data.technical ? "Előzetesből készül, próba jelöléssel." : "A részletek a hosszú videótól külön készülnek.")
                .font(.callout).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
        }
    }
    private func listItem(_ c:ReelClip,active:Bool,subtitle:String,icon:String,action:@escaping ()->Void)->some View {
        Button(action:action) {
            VStack(alignment:.leading,spacing:6) {
                HStack {
                    Label(String(ReelClip.clock(c.startMs).prefix(5)),systemImage:icon)
                    Spacer()
                    Text(c.shortLength)
                }.font(.caption.weight(.medium)).monospacedDigit()
                Text(c.title.isEmpty ? "Cím nélküli részlet":c.title).font(.headline).lineLimit(2)
                Text(subtitle).font(.callout).lineLimit(2).opacity(0.9)
            }.multilineTextAlignment(.leading).padding(11).frame(maxWidth:.infinity,alignment:.leading)
                .foregroundStyle(active ? Color.white:Color.primary)
                .background(active ? accent:StudioPalette.paper,in:RoundedRectangle(cornerRadius:12))
                .overlay(RoundedRectangle(cornerRadius:12).stroke(StudioPalette.outline))
                .contentShape(Rectangle())
        }.buttonStyle(.plain).accessibilityAddTraits(active ? .isSelected:[])
    }
    private var preview:some View {
        let fit=model.output==nil && model.clip?.layout=="fit"
        return VStack(spacing:8) {
            ZStack {
                Color.black
                if fit,let image=model.backdrop {
                    Image(nsImage:image).resizable().scaledToFill().frame(width:228,height:405)
                        .blur(radius:16).brightness(-0.2).clipped()
                }
                ReelPlayer(player:model.player,fill:!fit)
                    .frame(width:228,height:fit ? 128.25:405)
                if !model.activeCue.isEmpty {
                    Text(model.activeCue).font(.system(size:12,weight:.bold))
                        .foregroundStyle(.white).multilineTextAlignment(.center).lineLimit(4)
                        .padding(.horizontal,6).padding(.vertical,4)
                        .background(Color.black.opacity(0.74),in:RoundedRectangle(cornerRadius:6))
                        .frame(width:198).offset(y:98).allowsHitTesting(false)
                }
                if model.library?.technical==true && model.output==nil {
                    Text("PRÓBA").foregroundStyle(.white).font(.caption.bold()).shadow(radius:2).offset(y:-158)
                }
            }.frame(width:228,height:405).clipShape(RoundedRectangle(cornerRadius:13))
            HStack(spacing:7) {
                Button{model.seek(model.interval.lowerBound)}label:{Image(systemName:"backward.end.fill")}.help("Elejére")
                Button{model.play()}label:{Image(systemName:model.playing ? "pause.fill":"play.fill")}
                    .accessibilityLabel(model.playing ? "Szünet":"Részlet lejátszása")
                Slider(value:Binding(get:{Double(model.position)},set:{model.seek(Int($0))}),
                       in:Double(model.interval.lowerBound)...Double(model.interval.upperBound)).accessibilityLabel("Lejátszási hely")
                Text(String(format:"%d:%02d",(model.position-model.interval.lowerBound)/60000,((model.position-model.interval.lowerBound)/1000)%60))
                    .monospacedDigit().font(.caption)
            }.buttonStyle(.plain).foregroundStyle(accent)
            Text(model.output==nil ? "Képkivágás és felirat · vázlat":"Elkészült fájl · 1080 × 1920")
                .font(.caption).foregroundStyle(.secondary)
        }
    }
    private func inspector(_ data:ReelLibrary)->some View {
        ScrollView {
            VStack(alignment:.leading,spacing:12) {
                if let row=model.output {
                    HStack {
                        if model.isCurrent(row) {
                            Label("Aktuális változat",systemImage:"checkmark.circle.fill").foregroundStyle(Color(nsColor:.systemGreen))
                        } else {
                            Label("Korábbi változat",systemImage:"clock.arrow.circlepath").foregroundStyle(accent)
                        }
                        Spacer()
                        if let draft=model.clip {
                            Button(draft.archived ? "Az archívumban":"Vissza a vázlathoz"){model.showDraft(draft)}
                        }
                    }.font(.headline)
                    Text(row.clip.title).font(.title3.bold())
                    Text(row.created+" · "+row.clip.shortLength).font(.callout).foregroundStyle(.secondary)
                    Divider()
                    Text(row.clip.caption).textSelection(.enabled)
                    Button("Szöveg másolása"){copyText(row.clip)}
                    Divider()
                    let encoded=row.encoder=="h264_videotoolbox" ? "VideoToolbox":"Szoftveres kódolás"
                    Text("H.264 · 30 fps · AAC\n"+encoded+" · "+String(format:"%.1f",row.seconds).replacingOccurrences(of:".",with:",")+" mp")
                        .foregroundStyle(.secondary)
                    Text("Az MP4 mellett borítókép, magyar SRT és kísérőszöveg is van a mappában.").font(.callout)
                    Button("Új vázlat ebből"){model.add(copy:row.clip)}.disabled(model.clips.count>=200)
                } else if let i=model.index,let c=model.clip {
                    if c.archived {
                        Text(c.title).font(.title3.bold())
                        Text(c.caption)
                        Button("Vissza a vázlatok közé"){model.toggleArchive()}
                    } else {
                        HStack{
                            Text("Cím").font(.headline)
                            if c.title.unicodeScalars.count>125 {Text("\(c.title.unicodeScalars.count) / 150").font(.caption)}
                            Spacer()
                            Button{model.add(copy:c)}label:{Image(systemName:"plus.square.on.square")}.help("Másolat készítése")
                            Button{model.toggleArchive()}label:{Image(systemName:"archivebox")}.help("Archiválás, a videó megmarad")
                        }
                        TextField("A részlet címe",text:$model.clips[i].title).textFieldStyle(.roundedBorder)
                        HStack{
                            Text("Vágás · "+c.shortLength).font(.headline)
                            Spacer()
                            Button("Mondatok…"){model.pause();model.showTranscript=true}
                                .popover(isPresented:$model.showTranscript){transcript(data)}
                        }
                        edge("Kezdet",c.startMs,start:true)
                        edge("Vége",c.endMs,start:false)
                        if model.cutSentence {
                            HStack {
                                Label("A vágás megszakít egy feliratsort.",systemImage:"scissors")
                                Spacer()
                                if model.wholeSentence != nil {
                                    Button("Igazítás"){model.includeWholeSentence()}.help("A teljes feliratsor belefér a részletbe")
                                } else {Text("Rövidíts a Mondatoknál.")}
                            }.font(.callout).foregroundStyle(accent)
                        }
                        Picker("Képkivágás",selection:$model.clips[i].layout){
                            Text("Teljes kép").tag("fit");Text("Középre vágva").tag("crop")
                        }.pickerStyle(.segmented).labelsHidden()
                        Text(c.layout=="fit" ? "A termékek és a szélső árkártyák is látszanak." : "Nézd meg, hogy az arc, a termék és az ár is a képen marad-e.")
                            .font(.callout).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
                        Toggle("Magyar felirat a képen",isOn:$model.clips[i].burn)
                        HStack{
                            Text("Kísérőszöveg").font(.headline)
                            if c.caption.unicodeScalars.count>2000 {Text("\(c.caption.unicodeScalars.count) / 2200").font(.caption)}
                            Spacer()
                            Button{copyText(c)}label:{Image(systemName:"doc.on.doc")}.help("Cím és szöveg másolása")
                        }
                        TextEditor(text:$model.clips[i].caption).scrollContentBackground(.hidden).frame(height:82)
                            .padding(6).background(StudioPalette.canvas,in:RoundedRectangle(cornerRadius:8))
                            .accessibilityLabel("Kísérőszöveg")
                    }
                }
            }.padding(14).frame(maxWidth:.infinity,alignment:.leading)
        }.background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:14))
    }
    private func copyText(_ clip:ReelClip){
        NSPasteboard.general.clearContents()
        NSPasteboard.general.setString(clip.title+"\n\n"+clip.caption,forType:.string)
        model.message="A cím és a szöveg a vágólapon van."
    }
    private func edge(_ label:String,_ ms:Int,start:Bool)->some View {
        HStack(spacing:6){
            Text(label).frame(width:54,alignment:.leading)
            Button(ReelClip.clock(ms)){model.seek(start ? ms:max(model.interval.lowerBound,ms-1800))}
                .monospacedDigit().buttonStyle(.plain).foregroundStyle(accent)
                .help(start ? "Ugrás a részlet elejére":"Az utolsó másodpercek ellenőrzése")
            Spacer()
            ForEach([-500,500],id:\.self){offset in
                Button(offset<0 ? "−0,5":"+0,5"){model.trim(start:start,to:ms+offset)}
                    .accessibilityLabel(label+(offset<0 ? " fél másodperccel előrébb":" fél másodperccel később"))
            }
            Button{model.trim(start:start,to:model.position)}label:{Image(systemName:"scope")}.help("Beállítás a lejátszási helyre")
        }
    }
    private func transcript(_ data:ReelLibrary)->some View {
        VStack(alignment:.leading,spacing:10){
            HStack{Text("Válassz mondatot").font(.headline);Spacer();Button("Bezárás"){model.showTranscript=false}}
            ScrollViewReader{reader in
                ScrollView {
                    LazyVStack(alignment:.leading,spacing:9) {
                        ForEach(data.cues){cue in
                            HStack{
                                Text(String(ReelClip.clock(cue.startMs).prefix(5))).monospacedDigit().foregroundStyle(accent)
                                Text(cue.text).frame(maxWidth:.infinity,alignment:.leading).fixedSize(horizontal:false,vertical:true)
                                Button("Innen"){model.trim(start:true,to:cue.startMs);model.showTranscript=false}
                                    .disabled(cue.startMs>model.interval.upperBound-3000 || cue.startMs<model.interval.upperBound-90000)
                                Button("Eddig"){model.trim(start:false,to:cue.endMs);model.showTranscript=false}
                                    .disabled(cue.endMs<model.interval.lowerBound+3000 || cue.endMs>model.interval.lowerBound+90000)
                                Button{model.showTranscript=false;model.add(at:cue.startMs)}label:{Image(systemName:"plus")}.help("Új részlet innen")
                            }.id(cue.id)
                            Divider()
                        }
                    }
                }.onAppear{if let c=data.cues.first(where:{$0.endMs>model.position}){reader.scrollTo(c.id,anchor:.center)}}
            }
            Text("3–90 mp · A + gombbal külön vázlatot készíthetsz innen.").foregroundStyle(.secondary)
        }.padding().frame(width:564,height:355).background(StudioPalette.paper)
    }
    private func empty(_ data:ReelLibrary)->some View {
        VStack(spacing:14){
            Image(systemName:model.section==2 ? "archivebox":"film.stack").font(.largeTitle).foregroundStyle(accent)
            Text(["Válassz egy mondatot a videóból","Itt találod majd az elkészült videókat","Nincs archivált részlet"][model.section]).font(.headline)
            if model.section==0 {Button("Saját részlet készítése"){model.add()}}
            else {Button("Vissza a vázlatokhoz"){model.changeSection(0)}}
        }
    }
    @ViewBuilder private var footer:some View {
        HStack(spacing:12) {
            if model.busy {
                if model.operation=="export" {
                    ProgressView(value:Double(model.progress),total:100).frame(width:150)
                    Text("Videó készítése · \(model.progress)%").monospacedDigit()
                } else { ProgressView().controlSize(.small);Text(model.operation=="save" ? "Mentés…":"Videó és felirat ellenőrzése…") }
                Spacer()
            } else {
                if let invalid=model.invalidDraft,let reason=invalid.textIssue {
                    Text(reason).foregroundStyle(accent).lineLimit(2)
                    if invalid.id != model.selected || model.section != 0 {
                        Button("Javítás"){model.showDraft(invalid)}
                    }
                }
                else if !model.error.isEmpty {Text(model.error).foregroundStyle(.red).lineLimit(2).help(model.error)}
                else if model.section==0,let issue=model.issue {Text(issue).font(.callout)}
                else if model.changed {Text("Módosított vázlatok · bezáráskor mentem").font(.callout)}
                else {Text(model.message.isEmpty ? "Csak a Macen készül. Nem töltök fel semmit.":model.message).font(.callout)}
                Spacer()
                if model.changed {Button("Mentés"){model.perform("save")}}
                if let row=model.output {
                    Button("Mutasd a Finderben"){NSWorkspace.shared.activateFileViewerSelecting([URL(fileURLWithPath:row.path)])}.buttonStyle(.borderedProminent)
                } else if model.section==0 && model.clip != nil {
                    if let row=model.current {
                        Button("Kész videó megtekintése"){model.section=1;model.inspect(row)}.buttonStyle(.borderedProminent)
                    } else {
                        Button(model.library?.technical==true ? "Próbavideó készítése":"Reels-videó készítése"){
                            model.perform("export")
                        }.buttonStyle(.borderedProminent).disabled(!model.valid || model.issue != nil || model.invalidDraft != nil).accessibilityIdentifier("reel-export")
                    }
                }
            }
        }
    }
}
