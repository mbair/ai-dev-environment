import SwiftUI
import AVKit
import Combine

private func clock(_ t: Double) -> String {
    let n = Int(t.isFinite ? min(86_400_000,max(0,t)):0)
    return String(format:"%d:%02d",n/60,n%60)
}

private final class PlaybackState: ObservableObject { @Published var speed: Float = 0 }

private final class WaveformState: ObservableObject {
    @Published var peaks = [Float]()
    @Published var source:UUID?
    @Published var dragTime:Double?
    @Published var hoverTime:Double?
}

private struct ReviewScrubber: View {
    @ObservedObject var model: StudioModel
    let marks:[ReviewMark]
    @StateObject private var wave=WaveformState()
    private var duration:Double { max(0,model.duration) }
    private var position:Double { min(duration,max(0,wave.dragTime ?? model.playTime)) }
    private var visual:[Float] { wave.source == model.mediaToken ? wave.peaks : [] }

    private func jump(_ t:Double) {
        model.selectedLine=nil
        model.seek(t)
    }
    private func target(_ point:CGPoint,_ width:CGFloat) -> Double {
        let t=max(0,min(1,point.x/max(1,width)))*duration
        if point.y < 11, let closest=marks.min(by:{abs($0.seconds-t) < abs($1.seconds-t)}),
           abs(closest.seconds-t)*width <= duration*5 { return closest.seconds }
        return t
    }
    private func draw(_ c:inout GraphicsContext,_ size:CGSize) {
        guard duration>0 else{return}
        let scale=size.width/duration, head=position*scale
        let mid=size.height/2 + 3
        let samples=visual
        let columns=max(1,Int(size.width/3))
        if samples.isEmpty {
            c.fill(Path(CGRect(x:0,y:mid-2,width:size.width,height:4)),with:.color(StudioPalette.rose.opacity(0.23)))
            c.fill(Path(CGRect(x:0,y:mid-2,width:head,height:4)),with:.color(StudioPalette.rose))
        } else {
            var past=Path(), future=Path()
            for i in 0..<columns {
                let x=CGFloat(i)*size.width/CGFloat(columns)
                let lo=i*samples.count/columns, hi=max(lo+1,(i+1)*samples.count/columns)
                let amplitude=CGFloat(samples[lo..<hi].max() ?? 0)
                let height=max(1,sqrt(amplitude)*(size.height-11))
                let bar=CGRect(x:x,y:mid-height/2,width:2,height:height)
                if x<head {past.addRect(bar)} else {future.addRect(bar)}
            }
            c.fill(past,with:.color(StudioPalette.rose))
            c.fill(future,with:.color(Color(red:0.59,green:0.47,blue:0.46)))
        }
        for mark in marks {
            let x=min(size.width-2,max(2,mark.seconds*scale))
            let rect=CGRect(x:x-2,y:1,width:4,height:5)
            switch mark.kind {
            case .chapter: c.fill(Path(roundedRect:rect.insetBy(dx:-1,dy:0),cornerRadius:1),with:.color(StudioPalette.rose))
            case .subscribe: c.fill(Path(ellipseIn:rect.insetBy(dx:-1,dy:-0.5)),with:.color(.red))
            case .price,.pricePlan: c.fill(Path(ellipseIn:rect),with:.color(Color(red:0.08,green:0.42,blue:0.33)))
            case .cut: c.fill(Path(CGRect(x:x,y:2,width:1,height:4)),with:.color(.secondary))
            }
        }
        c.fill(Path(CGRect(x:min(size.width-2,head),y:6,width:2,height:size.height-6)),with:.color(StudioPalette.rose))
        c.fill(Path(ellipseIn:CGRect(x:head-4,y:mid-4,width:8,height:8)),with:.color(StudioPalette.rose))
    }
    var body: some View {
        GeometryReader { geo in
            let width=geo.size.width
            Canvas { c,s in draw(&c,s) }
            .contentShape(Rectangle())
            .gesture(DragGesture(minimumDistance:0)
                .onChanged { value in wave.dragTime=target(value.location,width) }
                .onEnded { value in
                    let t=target(value.location,width)
                    wave.dragTime=nil
                    jump(t)
                })
            .onContinuousHover { phase in
                switch phase {
                case let .active(point): wave.hoverTime=target(point,width)
                case .ended: wave.hoverTime=nil
                }
            }
            .overlay(alignment:.topLeading) {
                if let t=wave.dragTime ?? wave.hoverTime, duration>0 {
                    let name=marks.first(where:{$0.seconds==t})?.title
                    Text(clock(t)+(name.map{" · "+$0} ?? ""))
                        .lineLimit(1).font(.caption.monospacedDigit().weight(.medium))
                        .padding(.horizontal,7).padding(.vertical,4)
                        .background(StudioPalette.paper,in:RoundedRectangle(cornerRadius:6)).shadow(radius:2)
                        .frame(width:min(235,width))
                        .offset(x:max(0,min(width-235,width*t/duration-117)),y:-22)
                        .allowsHitTesting(false)
                }
            }
        }
        .frame(height:35)
        .accessibilityRepresentation {
            Slider(value:Binding(get:{position},set:{jump($0)}),in:0...max(1,duration))
                .accessibilityLabel(visual.isEmpty ? "Lejátszási hely":"Lejátszási hely a hanghullámon")
                .accessibilityValue(clock(position)+" / "+clock(duration))
        }
        .task(id:model.mediaToken) {
            let ticket=model.mediaToken
            wave.dragTime=nil
            wave.hoverTime=nil
            wave.source=nil
            wave.peaks=[]
            guard let url=model.shownURL else{return}
            let audio=await ReviewWaveform.load(url,tool:model.waveformTool)
            guard !Task.isCancelled,model.mediaToken==ticket,model.shownURL==url else{return}
            wave.peaks=audio
            wave.source=ticket
        }
    }
}

struct ReviewMenu: View {
    @ObservedObject var model:StudioModel
    private func item(_ mark:ReviewMark) -> some View {
        Button(clock(mark.seconds)+"   "+mark.title) {
            model.player.pause()
            model.selectedLine=nil
            model.seek(mark.seconds)
        }
    }
    var body:some View {
        let marks=model.reviewMarks
        if !marks.isEmpty {
            Menu {
                let chapters=marks.filter{$0.kind == .chapter}
                if !chapters.isEmpty {
                    Section("Fejezetek") { ForEach(chapters) { item($0) } }
                }
                ForEach(ReviewMark.Kind.allCases.filter{$0 != .chapter},id:\.self) { kind in
                    let group=marks.filter{$0.kind == kind}
                    if !group.isEmpty {
                        Menu(kind.rawValue+" · "+String(group.count)) {
                            ForEach(group) { item($0) }
                        }
                    }
                }
            } label:{ Label("Jelenetek",systemImage:"list.bullet.rectangle") }
            .fixedSize().help("Ugrás a kiválasztott jelenethez").accessibilityIdentifier("review-marks")
        }
    }
}

struct PreviewControls: View {
    @ObservedObject var model: StudioModel
    @StateObject private var form=PlaybackState()
    @FocusState private var focused:Bool
    private func move(_ forward:Bool) {
        model.selectedLine=nil
        model.seek(model.preferences.jump(from:model.player.currentTime().seconds,duration:model.duration,forward:forward))
    }
    private func playPause() {
        if model.player.rate == 0 { model.player.play() } else { model.player.pause() }
    }
    var body: some View {
        VStack(spacing:8) {
            NativePlayer(player:model.player).aspectRatio(16/9,contentMode:.fit)
                .clipShape(RoundedRectangle(cornerRadius:12))
            HStack(spacing:9) {
                Button { focused=true;playPause() } label: {
                    Image(systemName:form.speed == 0 ? "play.fill":"pause.fill").frame(width:17)
                }.accessibilityLabel(form.speed == 0 ? "Lejátszás":"Szünet").help("Lejátszás / szünet (szóköz)")
                jump(false)
                jump(true)
                ReviewScrubber(model:model,marks:model.reviewMarks)
                Text(clock(model.playTime)+" / "+clock(model.duration)).font(.caption.monospacedDigit())
                Button { model.captionsVisible.toggle() } label: {
                    Image(systemName:model.captionsVisible ? "sidebar.right":"captions.bubble")
                }.help(model.captionsVisible ? "Feliratpanel elrejtése":"Feliratpanel megjelenítése")
                 .accessibilityLabel(model.captionsVisible ? "Feliratpanel elrejtése":"Feliratpanel megjelenítése")
            }.fixedSize(horizontal:false,vertical:true)
        }.focusable().focusEffectDisabled().focused($focused)
         .onAppear { focused=true }
         .onKeyPress(keys:[.space,.leftArrow,.rightArrow]) { press in
            guard press.modifiers.isEmpty, model.stage == .review, !model.showSettings,
                  NSApp.keyWindow?.attachedSheet == nil, NSApp.keyWindow?.sheetParent == nil,
                  !(NSApp.keyWindow?.firstResponder is NSTextView) else{return .ignored}
            if press.key == .space { if press.phase != .repeat {playPause()} }
            else {move(press.key == .rightArrow)}
            return .handled
         }.onReceive(model.player.publisher(for:\.rate).receive(on:RunLoop.main)) { form.speed = $0 }
    }
    private func jump(_ forward:Bool) -> some View {
        Button {
            focused=true;move(forward)
        } label: {
            Text((forward ? "+":"−") + String(model.preferences.skipSeconds) + " mp").monospacedDigit()
        }.accessibilityLabel((forward ? "Előre ":"Vissza ") + String(model.preferences.skipSeconds) + " másodperc")
    }
}

private final class CaptionState: ObservableObject {
    @Published var search = ""
    @Published var matches = [CaptionLine]()
    @Published var autoFollow = true
}

struct PreviewCaptions: View {
    @ObservedObject var model: StudioModel
    @StateObject private var form=CaptionState()
    private var term: String { form.search.trimmingCharacters(in:.whitespacesAndNewlines) }
    private var results: [CaptionLine] { term.isEmpty ? model.lines : form.matches }
    private var playing: Int? {
        guard form.autoFollow,term.isEmpty else { return nil }
        return model.lines.first { $0.start <= model.playTime && model.playTime < $0.end }?.id
    }
    private func updateMatches() {
        let q = term
        form.matches = q.isEmpty ? [] : model.lines.filter { $0.text.localizedStandardContains(q) || clock($0.start).contains(q) }
    }
    var body: some View {
        Card {
            VStack(alignment:.leading,spacing:9) {
                HStack {
                    Text("Magyar felirat").font(.headline)
                    Spacer()
                    if model.legacyURL==nil,model.activeRevision != nil,let line=model.selectedLine {
                        Button {
                            model.player.pause()
                            model.correctedText=line.text
                            model.correctingCaption=true
                        } label: { Label("Javítás",systemImage:"pencil") }
                            .controlSize(.small).disabled(model.isWorking)
                            .accessibilityLabel("Kijelölt felirat javítása")
                            .accessibilityIdentifier("edit-selected-caption")
                    }
                    if !term.isEmpty { Text("\(form.matches.count) találat").font(.caption) }
                    else {
                        Button { form.autoFollow.toggle() } label: {
                            Image(systemName:form.autoFollow ? "location.fill":"location")
                                .foregroundStyle(form.autoFollow ? StudioPalette.rose:Color.secondary)
                        }.buttonStyle(.plain)
                         .help(form.autoFollow ? "Automatikus követés kikapcsolása":"Ugrás az aktuális mondathoz és követés")
                         .accessibilityLabel("Mondat követése").accessibilityValue(form.autoFollow ? "Be":"Ki")
                    }
                }
                if model.lines.isEmpty {
                    Text("Ehhez a változathoz nincs felirat.").foregroundStyle(.secondary)
                } else {
                    HStack(spacing:7) {
                        Image(systemName:"magnifyingglass").foregroundStyle(.secondary)
                        TextField("Keresés a feliratban",text:$form.search).textFieldStyle(.plain)
                        if !form.search.isEmpty {
                            Button { form.search = "" } label: { Image(systemName:"xmark.circle.fill") }
                                .buttonStyle(.plain).accessibilityLabel("Keresés törlése")
                        }
                    }.padding(7).background(StudioPalette.canvas,in:RoundedRectangle(cornerRadius:8))
                    if !term.isEmpty && results.isEmpty {
                        Text("Próbálj rövidebb szót vagy időpontot.").font(.callout).foregroundStyle(.secondary)
                    }
                }
                ScrollViewReader { proxy in
                    ScrollView {
                        LazyVStack(alignment:.leading,spacing:3) {
                            ForEach(results) { line in
                                Button {
                                    model.selectedLine=line
                                    model.player.pause()
                                    model.seek(line.start)
                                } label: {
                                    HStack(alignment:.top,spacing:8) {
                                        if model.preferences.showTimecodes {
                                            Text(clock(line.start)).monospacedDigit().font(.caption).foregroundStyle(.secondary)
                                        }
                                        Text(line.text).font(.system(size:CGFloat(model.preferences.captionSize)))
                                            .frame(maxWidth:.infinity,alignment:.leading)
                                    }.padding(.horizontal,6).padding(.vertical,6).contentShape(Rectangle())
                                     .background((model.selectedLine==line || (model.playTime>=line.start && model.playTime<line.end)) ? StudioPalette.quietRose:Color.clear,in:RoundedRectangle(cornerRadius:8))
                                }.buttonStyle(.plain).id(line.id)
                            }
                        }
                    }.onChange(of:playing,initial:true) { _,next in if let next { proxy.scrollTo(next,anchor:.center) } }
                     .onChange(of:form.search) { _,_ in
                         updateMatches()
                         if let id=form.matches.first?.id { proxy.scrollTo(id,anchor:.top) }
                     }
                }.frame(maxHeight:.infinity)
            }
        }
        .onAppear { form.autoFollow=model.preferences.followCaptions;updateMatches() }
        .onChange(of:model.preferences.followCaptions) { _,enabled in form.autoFollow=enabled }
        .onChange(of:model.lines) { _,_ in updateMatches() }
    }
}
