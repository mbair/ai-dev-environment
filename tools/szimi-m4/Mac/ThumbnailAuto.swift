import AppKit
import AVFoundation
import Vision
import ImageIO
import CoreImage
import CoreVideo

// Local-only. Face detection is used for framing, not identity recognition.
// Every photographic layer is a decoded video frame, cropped and scaled without filters.
struct Ref:Decodable {let videoId:String;let title:String;let file:String}
struct Refs:Decodable {let references:[Ref]}
struct Pick {let seconds:Double;let sourceSeconds:Double;let face:CGRect;let score:Double}
struct ImagePick {let picture:NSImage;let face:CGRect;let pick:Pick}
struct ThumbError:LocalizedError {let message:String;var errorDescription:String?{message}}
func fail(_ s:String)throws->Never {throw ThumbError(message:s)}
func words(_ s:String)->[String] {
 s.folding(options:[.diacriticInsensitive,.caseInsensitive],locale:Locale(identifier:"hu")).components(separatedBy:CharacterSet.alphanumerics.inverted).filter{$0.count>1}
}
func clean(_ s:String)->String {
 s.components(separatedBy:.newlines).first?.components(separatedBy:CharacterSet.letters.union(.decimalDigits).union(CharacterSet(charactersIn:" ?!&+–-")).inverted).joined().trimmingCharacters(in:.whitespacesAndNewlines) ?? ""
}
func short(_ s:String,_ n:Int=4)->String {
 let parts=clean(s).split(whereSeparator:{$0.isWhitespace})
 let result=parts.prefix(n).joined(separator:" ")
 return String(result.prefix(44)).trimmingCharacters(in:.whitespacesAndNewlines)
}
struct Copy {
 let category:String;let hook:String;let tag:String
 init(_ title:String){
  let t=title.folding(options:[.diacriticInsensitive,.caseInsensitive],locale:Locale(identifier:"hu"))
  let terms=[("tesco","Tesco"),("dm","dm"),("lidl","Lidl"),("aldi","Aldi"),("rossmann","Rossmann"),("spar","SPAR")]
  let brands=terms.filter{words(t).contains($0.0)}.map{$0.1}
  if t.contains("bevasarl") || t.contains("haul") {
   category=t.contains("karacsony") ? "Karácsonyi bevásárlás" : (brands.isEmpty ? "Bevásárlás" : brands.joined(separator:" + ")+" haul")
  } else if t.contains("vlogmas") {category="Vlogmas"}
  else if t.contains("smink") || t.contains("makeup") {category="Smink és szépség"}
  else if t.contains("karacsony") {category="Karácsonyi vlog"}
  else {category=short(title)}
  tag=brands.isEmpty ? "Beauty by Szimi":brands.joined(separator:" + ")
  let range=NSRange(title.startIndex...,in:title)
  if let regex=try? NSRegularExpression(pattern:"[0-9][0-9 . ]*[ ]?(?:Ft|forint)",options:[.caseInsensitive]),
     let match=regex.firstMatch(in:title,range:range),let r=Range(match.range,in:title) {
   let amount=String(title[r]).trimmingCharacters(in:.whitespacesAndNewlines)
   hook=amount+(title.contains("?") ? " — ELÉG?" : "")
  } else if title.contains("?"),let first=title.split(separator:"?").first {hook=short(String(first))+"?"}
  else {hook=short(title)}
 }
}
func rect(_ x:CGFloat,_ y:CGFloat,_ w:CGFloat,_ h:CGFloat)->NSRect{NSRect(x:x,y:720-y-h,width:w,height:h)}
func fill(_ r:NSRect,_ c:NSColor,_ rad:CGFloat=0){c.setFill();NSBezierPath(roundedRect:r,xRadius:rad,yRadius:rad).fill()}
func gradient(_ a:NSColor,_ b:NSColor,_ r:NSRect){NSGradient(starting:a,ending:b)?.draw(in:r,angle:18)}
func text(_ s:String,_ x:CGFloat,_ y:CGFloat,_ w:CGFloat,_ h:CGFloat,_ maxSize:CGFloat,_ font:String,_ c:NSColor){
 let p=NSMutableParagraphStyle();p.alignment = .center;p.lineBreakMode = .byWordWrapping
 var size=maxSize
 func attrs()->[NSAttributedString.Key:Any]{[.font:NSFont(name:font,size:size) ?? NSFont.systemFont(ofSize:size,weight:.heavy),.foregroundColor:c,.paragraphStyle:p]}
 var box=(s as NSString).boundingRect(with:NSSize(width:w-12,height:1000),options:[.usesLineFragmentOrigin,.usesFontLeading],attributes:attrs())
 while box.height>h-8 && size>26{size-=2;box=(s as NSString).boundingRect(with:NSSize(width:w-12,height:1000),options:[.usesLineFragmentOrigin,.usesFontLeading],attributes:attrs())}
 (s as NSString).draw(with:rect(x+6,y+(h-box.height)/2,w-12,box.height+4),options:[.usesLineFragmentOrigin,.usesFontLeading],attributes:attrs())
}
func crop(_ p:ImagePick,_ r:NSRect,_ zoom:CGFloat=1,_ radius:CGFloat=0){
 let iw=p.picture.size.width,ih=p.picture.size.height
 var sh=ih/zoom,sw=sh*r.width/r.height
 if sw>iw{sw=iw;sh=sw*r.height/r.width}
 // Enlarge crop if necessary so the complete face with margin is retained.
 let box=CGRect(x:p.face.minX*iw,y:p.face.minY*ih,width:p.face.width*iw,height:p.face.height*ih)
 let required=max(box.width*1.35/sw,box.height*1.35/sh)
 if required>1 {sw*=required;sh*=required}
 if sw>iw{sw=iw;sh=min(ih,sw*r.height/r.width)}
 if sh>ih{sh=ih;sw=min(iw,sh*r.width/r.height)}
 let cx=box.midX, cy=box.midY-0.18*sh
 let sx=max(0,min(iw-sw,min(cx-sw/2,box.minX))),sy=max(0,min(ih-sh,min(cy-sh/2,box.minY)))
 // Shift back to ensure face completely fits; bounds are always original photograph.
 let px=max(sx,min(iw-sw,box.maxX-sw)),py=max(sy,min(ih-sh,box.maxY-sh))
 NSGraphicsContext.saveGraphicsState()
 if radius>0{NSBezierPath(roundedRect:r,xRadius:radius,yRadius:radius).addClip()}
 p.picture.draw(in:r,from:NSRect(x:px,y:py,width:sw,height:sh),operation:.sourceOver,fraction:1)
 NSGraphicsContext.restoreGraphicsState()
}
func sparkle(_ x:CGFloat,_ y:CGFloat,_ s:CGFloat,_ c:NSColor){
 let p=NSBezierPath();let yy=720-y
 for (i,delta) in [(0,s),(s*0.18,s*0.18),(s,0),(s*0.18,-s*0.18),(0,-s),(-s*0.18,-s*0.18),(-s,0),(-s*0.18,s*0.18)].enumerated(){
  let point=NSPoint(x:x+delta.0,y:yy+delta.1);if i==0{p.move(to:point)}else{p.line(to:point)}
 };p.close();c.setFill();p.fill()
}
func colors(_ cg:CGImage)->[(CGFloat,CGFloat,CGFloat)]{
 let n=48;var pixels=[UInt8](repeating:0,count:n*n*4)
 guard let ctx=CGContext(data:&pixels,width:n,height:n,bitsPerComponent:8,bytesPerRow:n*4,space:CGColorSpace(name:CGColorSpace.sRGB)!,bitmapInfo:CGImageAlphaInfo.noneSkipLast.rawValue) else{return []}
 ctx.draw(cg,in:CGRect(x:0,y:0,width:n,height:n))
 return (0..<n*n).compactMap{i in
  // Edge strips largely represent backgrounds and graphic palettes rather than portraits.
  let x=i%n,y=i/n;guard x<10 || x>37 || y<6 || y>41 else{return nil}
  let c=NSColor(srgbRed:CGFloat(pixels[i*4])/255,green:CGFloat(pixels[i*4+1])/255,blue:CGFloat(pixels[i*4+2])/255,alpha:1)
  let sat=c.saturationComponent,bright=c.brightnessComponent
  guard sat>0.34,bright>0.2 else{return nil}
  return (c.hueComponent,sat,bright)
 }
}
func detect(_ cg:CGImage)throws->[VNFaceObservation]{
 let req=VNDetectFaceLandmarksRequest()
 req.usesCPUOnly=true
 do{try VNImageRequestHandler(cgImage:cg,options:[:]).perform([req]);return req.results ?? []}catch{
  let boxes=VNDetectFaceRectanglesRequest();boxes.usesCPUOnly=true
  try VNImageRequestHandler(cgImage:cg,options:[:]).perform([boxes]);return boxes.results ?? []
 }
}
struct Style {
 let dark:NSColor;let accent:NSColor;let pale:NSColor;let gold:NSColor;let right:Bool;let refs:[String]
 init(directory:URL,title:String){
  let loaded=(try? Data(contentsOf:directory.appendingPathComponent("manifest.json"))).flatMap{try? JSONDecoder().decode(Refs.self,from:$0)}?.references ?? []
  let stop=Set(["a","az","es","egy","volt","lett","hogy","meg","mar","ben","mit","mennyi","vege","igy","amit","terv"]);let terms=Set(words(title)).subtracting(stop);let ranked=loaded.enumerated().sorted{a,b in
   let x=terms.intersection(words(a.element.title)).count,y=terms.intersection(words(b.element.title)).count
   return x==y ? a.offset<b.offset:x>y
  }.prefix(3).map{$0.element}
  var hist=[Double](repeating:0,count:12);var ids=[String](),sides=[Bool]()
  for r in ranked where r.file==URL(fileURLWithPath:r.file).lastPathComponent {
   guard let provider=CGImageSourceCreateWithURL(directory.appendingPathComponent(r.file) as CFURL,nil),
         let cg=CGImageSourceCreateThumbnailAtIndex(provider,0,[kCGImageSourceCreateThumbnailFromImageAlways:true,kCGImageSourceThumbnailMaxPixelSize:480] as CFDictionary) else{continue}
   ids.append(r.videoId)
   for (h,s,v) in colors(cg){hist[min(11,Int(h*12))]+=Double(s*v)}
   if let face=(try? detect(cg))?.max(by:{$0.boundingBox.width<$1.boundingBox.width}){sides.append(face.boundingBox.midX>0.5)}
  }
  let bin=hist.indices.max(by:{hist[$0]<hist[$1]}) ?? 11
  let measured:CGFloat=hist[bin]>0 ? (CGFloat(bin)+0.5)/12:0.95
  // Warm orange pixels in food/skin/kitchen backgrounds do not define the red brand palette.
  // Map warm red/orange reference hues to the existing berry/red brand family.
  let hue:CGFloat=measured<0.17 ? 0.965 : measured
  // Warm neutral, berry, and gold are the fixed brand foundations; reference hue is used as accent.
  dark=NSColor(hue:hue,saturation:0.68,brightness:0.29,alpha:1)
  accent=NSColor(hue:hue,saturation:0.75,brightness:0.59,alpha:1)
  pale=NSColor(hue:hue,saturation:0.17,brightness:0.99,alpha:1)
  gold=NSColor(srgbRed:0.98,green:0.82,blue:0.55,alpha:1)
  right=sides.isEmpty || sides.filter{$0}.count*2>=sides.count;refs=ids
 }
}
func generator(_ u:URL,_ size:CGFloat)->AVAssetImageGenerator {
 let g=AVAssetImageGenerator(asset:AVURLAsset(url:u));g.appliesPreferredTrackTransform=true;g.maximumSize=CGSize(width:size,height:size)
 g.requestedTimeToleranceBefore = .zero;g.requestedTimeToleranceAfter = .zero;return g
}
final class FrameReader {
 let video:URL,ffmpeg:URL,g:AVAssetImageGenerator
 let size:Int
 var native=true
 init(_ video:URL,_ ffmpeg:URL,_ size:Int){self.video=video;self.ffmpeg=ffmpeg;self.size=size;g=generator(video,CGFloat(size))}
 func shot(_ sec:Double)throws->CGImage{
  if native {do{return try g.copyCGImage(at:CMTime(seconds:sec,preferredTimescale:600),actualTime:nil)}catch{native=false}}
  let p=Process(),pipe=Pipe()
  p.executableURL=ffmpeg;p.arguments=["-hide_banner","-loglevel","error","-ss",String(format:"%.3f",sec),"-i",video.path,"-frames:v","1","-vf","scale=\(size):-2","-c:v","png","-f","image2pipe","pipe:1"]
  p.standardOutput=pipe;p.standardError=FileHandle.nullDevice;try p.run()
  let data=pipe.fileHandleForReading.readDataToEndOfFile();p.waitUntilExit()
  guard p.terminationStatus==0,let src=CGImageSourceCreateWithData(data as CFData,nil),let cg=CGImageSourceCreateImageAtIndex(src,0,nil) else{try fail("A képkocka nem olvasható.")}
  return cg
 }
}
func save(_ dest:URL,_ name:String,_ block:()->Void)throws {
 guard let rep=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:1280,pixelsHigh:720,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0),let ctx=NSGraphicsContext(bitmapImageRep:rep) else{try fail("Hibás indexkép méret.")}
 rep.size=NSSize(width:1280,height:720)
 NSGraphicsContext.saveGraphicsState();NSGraphicsContext.current=ctx;ctx.imageInterpolation = .high
 block();ctx.flushGraphics();NSGraphicsContext.restoreGraphicsState()
 for q in [0.91,0.82,0.70]{
  if let d=rep.representation(using:.jpeg,properties:[.compressionFactor:q]),d.count<2_000_000{try d.write(to:dest.appendingPathComponent(name+".jpg"),options:.atomic);return}
 };try fail("Az indexkép túl nagy.")
}
// A generated image is never allowed to contain the current portrait. The local
// Foreground mask preserves real camera pixels. Protect the interior of the face without adding a background rectangle.
func protectedPortrait(_ p:ImagePick)throws->ImagePick{
 guard let cg=p.picture.cgImage(forProposedRect:nil,context:nil,hints:nil) else{try fail("A portré nem olvasható.")}
 let original=CIImage(cgImage:cg),extent=original.extent
 let request=VNGeneratePersonSegmentationRequest();request.qualityLevel = .accurate
 try VNImageRequestHandler(cgImage:cg,options:[:]).perform([request])
 guard let result=request.results?.first else{try fail("A portré háttere nem különíthető el.")}
 let raw=CIImage(cvPixelBuffer:result.pixelBuffer)
 let scaled=raw.transformed(by:CGAffineTransform(scaleX:extent.width/raw.extent.width,y:extent.height/raw.extent.height)).cropped(to:extent)
 // Include foreground products and props, which the person-only mask may omit.
 var foreground=scaled
 let instances=VNGenerateForegroundInstanceMaskRequest()
 let handler=VNImageRequestHandler(cgImage:cg,options:[:])
 if (try? handler.perform([instances])) != nil,let observed=instances.results?.first,!observed.allInstances.isEmpty,
    let buffer=try? observed.generateScaledMaskForImage(forInstances:observed.allInstances,from:handler) {
  let props=CIImage(cvPixelBuffer:buffer)
  let sized=props.transformed(by:CGAffineTransform(scaleX:extent.width/props.extent.width,y:extent.height/props.extent.height)).cropped(to:extent)
  foreground=sized.applyingFilter("CIMaximumCompositing",parameters:[kCIInputBackgroundImageKey:scaled]).cropped(to:extent)
 }
 let bounds=CGRect(x:p.face.minX*extent.width,y:p.face.minY*extent.height,width:p.face.width*extent.width,height:p.face.height*extent.height)
 let face=bounds.insetBy(dx:bounds.width*0.22,dy:bounds.height*0.18).intersection(extent)
 let mask=CIImage(color:CIColor(red:1,green:1,blue:1)).cropped(to:face).composited(over:foreground).cropped(to:extent)
 let transparent=CIImage(color:CIColor(red:0,green:0,blue:0,alpha:0)).cropped(to:extent)
 guard let blend=CIFilter(name:"CIBlendWithMask",parameters:[kCIInputImageKey:original,kCIInputBackgroundImageKey:transparent,kCIInputMaskImageKey:mask])?.outputImage,
       let cut=CIContext().createCGImage(blend,from:extent) else{try fail("A portré maszkja hibás.")}
 return ImagePick(picture:NSImage(cgImage:cut,size:p.picture.size),face:p.face,pick:p.pick)
}
func layer(_ dest:URL,_ name:String,_ block:()->Void)throws{
 guard let rep=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:1280,pixelsHigh:720,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0),let ctx=NSGraphicsContext(bitmapImageRep:rep) else{try fail("Hibás képréteg.")}
 rep.size=NSSize(width:1280,height:720);NSGraphicsContext.saveGraphicsState();NSGraphicsContext.current=ctx
 ctx.cgContext.clear(CGRect(x:0,y:0,width:1280,height:720));ctx.imageInterpolation = .high
 block();ctx.flushGraphics();NSGraphicsContext.restoreGraphicsState()
 guard let png=rep.representation(using:.png,properties:[:]) else{try fail("A képréteg nem menthető.")}
 try png.write(to:dest.appendingPathComponent(name+".png"),options:.atomic)
}
func cover(_ im:NSImage,_ r:NSRect){
 let scale=max(r.width/im.size.width,r.height/im.size.height),w=r.width/scale,h=r.height/scale
 im.draw(in:r,from:CGRect(x:(im.size.width-w)/2,y:(im.size.height-h)/2,width:w,height:h),operation:.sourceOver,fraction:1)
}
@main struct ThumbnailAuto {
 static func main(){
  do{try run()}catch{fputs("Indexkép: "+error.localizedDescription+"\n",stderr);exit(1)}
 }
 static func run()throws {
  let a=CommandLine.arguments
  if a.count==4 && a[1]=="--refresh-ai-portraits" {
   let root=URL(fileURLWithPath:a[2]),out=URL(fileURLWithPath:a[3])
   guard let plan=try JSONSerialization.jsonObject(with:Data(contentsOf:out.appendingPathComponent("ai-plan.json"))) as? [String:Any],
      let frames=plan["frames"] as? [[String:Double]],frames.count==3,let source=plan["source"] as? String,
      let sides=plan["sides"] as? [String],sides.count==3 else{try fail("Hiányos portréterv.")}
   let reader=FrameReader(URL(fileURLWithPath:source),root.appendingPathComponent(".local/bin/ffmpeg"),1920)
   for (i,f) in frames.enumerated(){
    guard let ss=f["sourceSeconds"],let vs=f["videoSeconds"] else{try fail("Hiányos képkocka.")}
    let cg=try reader.shot(ss)
    guard let face=try detect(cg).max(by:{$0.boundingBox.width<$1.boundingBox.width}) else{try fail("A portré nem található.")}
    let pick=Pick(seconds:vs,sourceSeconds:ss,face:face.boundingBox,score:0)
    let image=ImagePick(picture:NSImage(cgImage:cg,size:NSSize(width:cg.width,height:cg.height)),face:face.boundingBox,pick:pick)
    let subject=(try? protectedPortrait(image)) ?? image
    try layer(out,"portrait-\(i)"){crop(subject,rect(sides[i]=="right" ? 640:0,0,640,720),1.25,subject.picture==image.picture ? 18:0)}
   }
   print("Portrék javítva új képgenerálás nélkül.")
   return
  }
  if a.count==3 && a[1]=="--compose-ai" {
   let out=URL(fileURLWithPath:a[2]),plan=out.appendingPathComponent("ai-plan.json")
   guard let data=try? Data(contentsOf:plan),var manifest=(try? JSONSerialization.jsonObject(with:data)) as? [String:Any] else{try fail("Hiányzik az AI képrétegterv.")}
   for (i,name) in ["A-Markahu","B-Figyelemfelkelto","C-Kreativ"].enumerated(){
    guard let back=NSImage(contentsOf:out.appendingPathComponent("background-\(i).png")),let portrait=NSImage(contentsOf:out.appendingPathComponent("portrait-\(i).png")) else{try fail("Hiányos AI képcsomag.")}
    try save(out,name){cover(back,rect(0,0,1280,720));portrait.draw(in:rect(0,0,1280,720))}
   }
   manifest["backend"]="chatgpt-image";manifest["portraitPreserved"]=true
   try JSONSerialization.data(withJSONObject:manifest,options:[.prettyPrinted,.sortedKeys]).write(to:out.appendingPathComponent("manifest.json"),options:.atomic)
   print("3 ChatGPT képgenerálással készült indexkép elkészült.")
   return
  }
  guard (a.count==7 || a.count==8),let version=Int(a[3]),version>0 else{try fail("Használat: root project version preview title output [--prepare-ai]")}
  let root=URL(fileURLWithPath:a[1]),project=URL(fileURLWithPath:a[2]),preview=URL(fileURLWithPath:a[4]),title=a[5],out=URL(fileURLWithPath:a[6])
  guard title.trimmingCharacters(in:.whitespacesAndNewlines).count>=3 else{try fail("A videó címe még hiányzik.")}
  let asset=AVURLAsset(url:preview),duration=asset.duration.seconds
  guard duration.isFinite,duration>1 else{try fail("Nincs lejátszható videó.")}
  let total=Int((duration*30).rounded())
  var source=preview,map:Scenes?=nil
  let plan=project.appendingPathComponent("Munka/v\(version)/plan.json")
  if let data=try? Data(contentsOf:plan),let obj=(try? JSONSerialization.jsonObject(with:data)) as? [String:Any],
     let name=obj["source"] as? String,name==URL(fileURLWithPath:name).lastPathComponent,
     let mapping=Scenes(project,version,total) {
   let original=project.appendingPathComponent("01-Szembol").appendingPathComponent(name)
   if FileManager.default.fileExists(atPath:original.path){source=original;map=mapping}
  }
  let ffmpeg=root.appendingPathComponent(".local/bin/ffmpeg"),g=FrameReader(source,ffmpeg,960)
  var picks=[Pick]()
  let n=duration<30 ? 70:240
  for i in 0..<n{
   let sec=min(duration-0.2,max(0.1,duration*(0.035+0.93*Double(i)/Double(n-1))))
   var ss=sec
   if let map=map{let idx=min(map.frames.count-1,Int(sec*30));guard map.frames[idx]>=0 else{continue};ss=Double(map.frames[idx])/30}
   let cg:CGImage;let faces:[VNFaceObservation];do{cg=try g.shot(ss);faces=try detect(cg)}catch{if i==0{fputs("Mintavétel: "+error.localizedDescription+"\n",stderr)};continue}
   let large=faces.filter{$0.boundingBox.width>0.07 && $0.boundingBox.height>0.12}
   guard large.count==1,let f=large.first else{continue}
   let b=f.boundingBox
   guard b.minY>0.06,b.maxY<0.98,b.minX>0.01,b.maxX<0.99, b.height>0.16, f.confidence>0.5 else{continue}
   let yaw=abs(f.yaw?.doubleValue ?? 0),roll=abs(f.roll?.doubleValue ?? 0)
   guard yaw<0.48,roll<0.36 else{continue}
   let eyes=f.landmarks == nil || (f.landmarks?.leftEye != nil && f.landmarks?.rightEye != nil)
   guard eyes else{continue}
   func openEye(_ eye:VNFaceLandmarkRegion2D?)->Bool {
    guard let pts=eye?.normalizedPoints,pts.count>3 else{return false}
    let dx=(pts.map(\.x).max() ?? 0)-(pts.map(\.x).min() ?? 0)
    let dy=(pts.map(\.y).max() ?? 0)-(pts.map(\.y).min() ?? 0)
    return dx>0 && dy/dx>0.19
   }
   guard openEye(f.landmarks?.leftEye),openEye(f.landmarks?.rightEye) else{continue}
   var expression=0.0
   if let pts=f.landmarks?.outerLips?.normalizedPoints,pts.count>5,
      let left=pts.min(by:{$0.x<$1.x}),let right=pts.max(by:{$0.x<$1.x}) {
    let width=max(0.01,right.x-left.x),hi=pts.map(\.y).max() ?? 0,lo=pts.map(\.y).min() ?? 0
    // Moderate mouth aperture and naturally raised corners are preferable to talking blinks/puckers.
    let aperture=(hi-lo)/width
    expression=Double(((left.y+right.y)/2-(hi+lo)/2)/width)*5.5 - Double(max(0,aperture-0.32))*2.2 // smile, not speech
   }
   let quality=VNDetectFaceCaptureQualityRequest()
   quality.usesCPUOnly=true;quality.inputFaceObservations=[f]
   try? VNImageRequestHandler(cgImage:cg,options:[:]).perform([quality])
   let capture=Double(quality.results?.first?.faceCaptureQuality ?? 0.4)
   let score=Double(b.height)*0.7-yaw*1.1-roll*0.5-abs(Double(b.midX)-0.5)*0.18+Double(f.confidence)*0.2+expression+capture*1.4
   picks.append(Pick(seconds:sec,sourceSeconds:ss,face:b,score:score))
  }
  var shortlist=[Pick]()
  for p in picks.sorted(by:{$0.score>$1.score}) where shortlist.allSatisfy({abs($0.seconds-p.seconds)>max(0.4,duration*0.012)}){
   shortlist.append(p);if shortlist.count==20{break}
  }
  let chosen=Array(shortlist.prefix(3))
  guard chosen.count==3 else{try fail("Nem találtam három megfelelő, egyetlen jól látható arcot tartalmazó jelenetet. Válassz képkockát kézzel.")}
  let full=FrameReader(source,ffmpeg,1920)
  let images=try chosen.map{p->ImagePick in let cg=try full.shot(p.sourceSeconds);return ImagePick(picture:NSImage(cgImage:cg,size:NSSize(width:cg.width,height:cg.height)),face:p.face,pick:p)}
  let style=Style(directory:root.appendingPathComponent(".local/thumbnail-references"),title:title)
  let copy=Copy(title),white=NSColor.white
  try FileManager.default.createDirectory(at:out,withIntermediateDirectories:true)
  if a.last=="--prepare-ai"{
   // One small numbered sheet, not the full video, for visual selection.
   let alternatives=try shortlist.map{p->ImagePick in let cg=try g.shot(p.sourceSeconds);return ImagePick(picture:NSImage(cgImage:cg,size:NSSize(width:cg.width,height:cg.height)),face:p.face,pick:p)}
   try save(out,"portrait-candidates"){
    fill(rect(0,0,1280,720),.black)
    for (i,p) in alternatives.enumerated(){
     let x=CGFloat(i%5)*256,y=CGFloat(i/5)*180
     crop(p,rect(x+3,y+3,250,151),1.35)
     fill(rect(x+3,y+154,250,23),.black)
     text(String(i+1),x+3,y+153,250,25,18,"AvenirNext-Bold",.white)
    }
   }

   let sides=["right","left","right"]
   for (i,image) in images.enumerated(){
    let subject:ImagePick
    do{subject=try protectedPortrait(image)}catch{subject=image}
    // Crop only original pixels, including a safe face margin. If segmentation fails,
    // a real unmodified photographic panel is used instead of an invented person.
    let x:CGFloat=sides[i]=="right" ? 640:0
    try layer(out,"portrait-\(i)"){crop(subject,rect(x,0,640,720),1.25,subject.picture==image.picture ? 18:0)}
   }
   let plan:[String:Any]=["version":version,"title":title,"source":source.path,"originalMapped":map != nil,"references":style.refs,"frames":chosen.map{["videoSeconds":$0.seconds,"sourceSeconds":$0.sourceSeconds]},"requiresReview":true,"portraitCandidates":shortlist.enumerated().map{["id":$0.offset+1,"videoSeconds":$0.element.seconds,"sourceSeconds":$0.element.sourceSeconds,"score":$0.element.score]},"portraitSelection":"local","files":["A-Markahu.jpg","B-Figyelemfelkelto.jpg","C-Kreativ.jpg"],"sides":sides,"category":copy.category,"hook":copy.hook,"tag":copy.tag]
   try JSONSerialization.data(withJSONObject:plan,options:[.prettyPrinted,.sortedKeys]).write(to:out.appendingPathComponent("ai-plan.json"),options:.atomic)
   print("Eredeti portrérétegek elkészültek.")
   return
  }
  let ax:CGFloat=style.right ? 0:640,ap:CGFloat=style.right ? 640:0
  try save(out,"A-Markahu"){
   gradient(style.dark,style.accent,rect(0,0,1280,720));crop(images[0],rect(ap,0,640,720),1.08)
   fill(rect(ax+(style.right ? 633:0),0,7,720),style.gold)
   fill(rect(ax+135,43,370,54),style.pale,18);text(copy.tag,ax+145,43,350,54,30,"AvenirNext-DemiBold",style.dark)
   text(copy.category.uppercased(),ax+24,130,592,250,104,"Georgia-Bold",white)
   text(copy.hook.uppercased(),ax+22,415,596,190,126,"AvenirNext-Heavy",style.gold)
   sparkle(ax+570,93,26,style.gold)
  }
  let bx:CGFloat=style.right ? 650:0,bp:CGFloat=style.right ? 0:650
  try save(out,"B-Figyelemfelkelto"){
   gradient(style.pale,style.pale.blended(withFraction:0.18,of:style.accent) ?? style.pale,rect(0,0,1280,720))
   fill(rect(bp+14,18,616,684),white,34);crop(images[1],rect(bp+24,28,596,664),1.15,26)
   fill(rect(bx+44,46,540,58),style.dark,16);text(copy.tag,bx+54,46,520,58,33,"AvenirNext-DemiBold",white)
   text(copy.hook.uppercased(),bx+20,145,600,310,140,"AvenirNext-Heavy",style.accent)
   text(copy.category.uppercased(),bx+33,475,574,145,72,"AvenirNext-Heavy",style.dark)
   sparkle(bx+575,128,24,style.accent)
  }
  try save(out,"C-Kreativ"){
   gradient(style.pale,style.pale.blended(withFraction:0.13,of:style.accent) ?? style.pale,rect(0,0,1280,720))
   fill(rect(26,24,514,672),white,30);crop(images[2],rect(36,34,494,652),1.30,22)
   text(copy.category,561,20,689,168,91,"Georgia-BoldItalic",style.dark)
   fill(rect(566,207,680,292),white,25);crop(images[0],rect(576,217,660,272),1,17)
   fill(rect(563,524,683,132),style.accent,26);text(copy.hook,580,528,649,120,88,"AvenirNext-Heavy",white)
  }
  let manifest:[String:Any]=["version":version,"title":title,"source":source.path,"originalMapped":map != nil,"references":style.refs,"frames":chosen.map{["videoSeconds":$0.seconds,"sourceSeconds":$0.sourceSeconds]},"requiresReview":true,"files":["A-Markahu.jpg","B-Figyelemfelkelto.jpg","C-Kreativ.jpg"]]
  try JSONSerialization.data(withJSONObject:manifest,options:[.prettyPrinted,.sortedKeys]).write(to:out.appendingPathComponent("manifest.json"),options:.atomic)
  print("3 indexkép elkészült • \(style.refs.count) stílusreferencia • vizuális jóváhagyás szükséges.")
 }
}
