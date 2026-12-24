import SwiftUI
import Combine
import AVFoundation

// The sheet holds the selected revision, not a binding to the next active one.
struct CutRequest: Identifiable {
    let id = UUID()
    let project: String
    let revision: Revision
    let media: UUID
    let movie: URL
    let spans: [[Int]]
    let selection: Range<Int>
    let prices: [PriceEvent]
    let lines: [CaptionLine]
    let volume: Float
    let total: Int
}

private func cutTime(_ ms:Int) -> String {
    String(format:"%d:%02d,%03d",ms/60000,(ms/1000)%60,ms%1000)
}

struct CutReview: View {
    let request: CutRequest
    let commit: (Int,Int) -> Void
    let cancel: () -> Void
    private final class Form: ObservableObject {
        @Published var lower: Int
        @Published var upper: Int
        @Published var audition: Audition?
        @Published var note = ""
        @Published var loading = false
        let player = AVPlayer()
        init(_ range:Range<Int>) {
            lower=range.lowerBound
            upper=range.upperBound
        }
    }
    private struct Audition: Equatable {
        let id = UUID()
        let after: Bool
    }
    @StateObject private var form:Form

    init(request: CutRequest, commit:@escaping (Int,Int)->Void, cancel:@escaping ()->Void) {
        self.request=request
        self.commit=commit
        self.cancel=cancel
        _form=StateObject(wrappedValue:Form(request.selection))
    }

    private var impact: CutImpact? { CutImpact(spans:request.spans,start:form.lower,end:form.upper) }
    private func resetPlayback() {
        form.audition=nil
        form.player.pause()
        form.player.replaceCurrentItem(with:nil)
        form.note=""
        form.loading=false
    }
    private func play(_ after:Bool) {
        resetPlayback()
        form.loading=true
        form.audition=Audition(after:after)
    }
    private func boundary(_ name:String,_ value:Binding<Int>,_ range:ClosedRange<Int>) -> some View {
        HStack(spacing:10) {
            Text(name).frame(width:52,alignment:.leading)
            Slider(value:Binding(get:{Double(value.wrappedValue)},set:{v in
                resetPlayback()
                value.wrappedValue=min(range.upperBound,max(range.lowerBound,Int(v.rounded())))
            }),in:Double(range.lowerBound)...Double(max(range.lowerBound+1,range.upperBound)))
            .disabled(range.lowerBound==range.upperBound)
            .accessibilityLabel(name).accessibilityValue(cutTime(value.wrappedValue))
            Text(cutTime(value.wrappedValue)).monospacedDigit().frame(minWidth:83,alignment:.trailing)
            Stepper(name,onIncrement:{
                resetPlayback()
                value.wrappedValue=min(range.upperBound,value.wrappedValue+100)
            },onDecrement:{
                resetPlayback()
                value.wrappedValue=max(range.lowerBound,value.wrappedValue-100)
            }).labelsHidden().accessibilityLabel(name+" finomítása tizedmásodpercenként")
        }
    }

    @ViewBuilder private func impactSummary(_ cut:CutImpact) -> some View {
        let affected=request.prices.filter{cut.touches($0.startMs,$0.endMs)}
        let captions=request.lines.filter { line in
            guard line.start.isFinite,line.end.isFinite,line.start>=0,line.end<=86_400 else{return false}
            return cut.touches(Int((line.start*1000).rounded()),Int((line.end*1000).rounded()))
        }
        VStack(alignment:.leading,spacing:9) {
            Text("Mi változik?").font(.headline)
            Label("Kimarad "+cutTime(cut.removedMS),systemImage:"scissors").monospacedDigit()
            if cut.removedMS>form.upper-form.lower {
                Label("Az ismétlődő részekből is kivesszük.",systemImage:"repeat").foregroundStyle(StudioPalette.rose)
            }
            if !captions.isEmpty {
                Text("Érintett feliratsorok (\(captions.count))").font(.callout.weight(.medium))
                ForEach(captions) { line in
                    Text(line.text).strikethrough().foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
                }
            }
            if !affected.isEmpty {
                Label("Árkártya is érintett (\(affected.count))",systemImage:"tag").foregroundStyle(StudioPalette.rose)
                Text(affected.map(\.name).joined(separator:", ")).lineLimit(2)
            }
            if !cut.canApply {
                Text("Maradjon legalább egy másodperc a videóból.").foregroundStyle(StudioPalette.rose)
            }
        }.frame(maxWidth:.infinity,alignment:.leading)
    }

    var body: some View {
        VStack(alignment:.leading,spacing:12) {
            HStack {
                Label("Kivágás ellenőrzése",systemImage:"scissors").font(.title3.bold())
                Text("v\(request.revision.id)").foregroundStyle(.secondary)
                Spacer()
                Button("Kijelölés visszaállítása") {
                    resetPlayback()
                    form.lower=request.selection.lowerBound
                    form.upper=request.selection.upperBound
                }.disabled(form.lower==request.selection.lowerBound && form.upper==request.selection.upperBound)
            }
            HStack(alignment:.top,spacing:18) {
                VStack(spacing:8) {
                    ZStack {
                        NativePlayer(player:form.player)
                        if form.loading {ProgressView().controlSize(.small)}
                        else if form.player.currentItem==nil {
                            Button {play(true)} label:{
                                Label("Vágás megtekintése",systemImage:"play.fill")
                            }.disabled(impact?.canApply != true).buttonStyle(.borderedProminent)
                        }
                    }.frame(width:365,height:205).background(Color.black).clipShape(RoundedRectangle(cornerRadius:10))
                    HStack {
                        Button {play(false)} label:{Label("Eredeti rész",systemImage:"play")}
                        Button {play(true)} label:{Label("Vágás után",systemImage:"play.fill")}
                            .disabled(impact?.canApply != true)
                    }
                }
                if let cut=impact {
                    ScrollView {impactSummary(cut)}.frame(height:244)
                }
            }
            if !form.note.isEmpty {Text(form.note).font(.callout).foregroundStyle(StudioPalette.rose)}
            boundary("Kezdet",$form.lower,0...max(0,form.upper-1))
            boundary("Vége",$form.upper,min(request.total,form.lower+1)...request.total)
            Text("A próba legfeljebb két másodpercet mutat a vágás mindkét oldalán. A kép és a hang együtt változik.")
                .font(.callout).foregroundStyle(.secondary)
            Divider()
            HStack {
                Text("Az előző változat megmarad.").foregroundStyle(.secondary)
                Spacer()
                Button("Mégsem") {resetPlayback();cancel()}.keyboardShortcut(.cancelAction)
                Button("Kivágás új változatba") {
                    resetPlayback()
                    commit(form.lower,form.upper)
                }.buttonStyle(.borderedProminent).disabled(impact?.canApply != true || form.loading)
            }
        }.padding(20).frame(width:680).background(StudioPalette.paper).tint(StudioPalette.rose)
         .task(id:form.audition) {
            guard let job=form.audition,let cut=impact else{return}
            do {
                let item=try await cut.audition(url:request.movie,after:job.after)
                guard !Task.isCancelled,job==form.audition else{return}
                form.loading=false
                form.player.volume=request.volume
                form.player.replaceCurrentItem(with:item)
                form.player.play()
            } catch {
                guard !Task.isCancelled,job==form.audition else{return}
                form.loading=false
                form.note="A mintát nem sikerült megnyitni. Ellenőrizd az előzetest a kivágás előtt."
            }
         }.onDisappear {resetPlayback()}
    }
}
