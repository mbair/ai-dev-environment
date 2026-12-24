import SwiftUI
import AVKit
import Combine

private func clock(_ t: Double) -> String {
    let n = Int(t.isFinite ? min(86_400_000,max(0,t)):0)
    return String(format:"%d:%02d",n/60,n%60)
}

private final class PlaybackState: ObservableObject { @Published var speed: Float = 0 }

struct PreviewControls: View {
    @ObservedObject var model: StudioModel
    @StateObject private var form=PlaybackState()
    var body: some View {
        VStack(spacing:8) {
            NativePlayer(player:model.player).aspectRatio(16/9,contentMode:.fit)
                .clipShape(RoundedRectangle(cornerRadius:12))
            HStack(spacing:9) {
                Button { form.speed == 0 ? model.player.play():model.player.pause() } label: {
                    Image(systemName:form.speed == 0 ? "play.fill":"pause.fill").frame(width:17)
                }.accessibilityLabel(form.speed == 0 ? "Lejátszás":"Szünet").help("Lejátszás / szünet")
                jump(false)
                jump(true)
                Slider(value:Binding(
                    get:{ min(max(0,model.playTime.isFinite ? model.playTime:0),max(1,model.duration)) },
                    set:{ model.seek($0) }),in:0...max(1,model.duration))
                    .accessibilityLabel("Lejátszási hely")
                Text(clock(model.playTime)+" / "+clock(model.duration)).font(.caption.monospacedDigit())
                Button { model.captionsVisible.toggle() } label: {
                    Image(systemName:model.captionsVisible ? "sidebar.right":"captions.bubble")
                }.help(model.captionsVisible ? "Feliratpanel elrejtése":"Feliratpanel megjelenítése")
                 .accessibilityLabel(model.captionsVisible ? "Feliratpanel elrejtése":"Feliratpanel megjelenítése")
            }.fixedSize(horizontal:false,vertical:true)
        }.onReceive(model.player.publisher(for:\.rate).receive(on:RunLoop.main)) { form.speed = $0 }
    }
    private func jump(_ forward:Bool) -> some View {
        Button {
            model.seek(model.preferences.jump(from:model.player.currentTime().seconds,duration:model.duration,forward:forward))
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
