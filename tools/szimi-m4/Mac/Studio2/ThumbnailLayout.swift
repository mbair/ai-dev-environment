import AppKit
// Local vector type/layout only, no face retouch or generated portrait.
// Usage: helper output-directory title subtitle frame1 frame2 frame3
let args=CommandLine.arguments
guard args.count==7 else{fatalError("thumbnail-layout <out> <title> <subtitle> <3 source frames>")}
let out=URL(fileURLWithPath:args[1])
let title=String(args[2].prefix(100)), subtitle=String(args[3].prefix(80))
let inputs=args[4...6].map{NSImage(contentsOfFile:$0)}
guard inputs.allSatisfy({$0 != nil}) else{fatalError("Unreadable source frame")}
let W:CGFloat=1280,H:CGFloat=720
func rect(_ x:CGFloat,_ y:CGFloat,_ w:CGFloat,_ h:CGFloat)->NSRect{NSRect(x:x,y:H-y-h,width:w,height:h)}
func color(_ h:UInt32)->NSColor{NSColor(srgbRed:CGFloat((h>>16)&255)/255,green:CGFloat((h>>8)&255)/255,blue:CGFloat(h&255)/255,alpha:1)}
let berry=color(0x922344),deep=color(0x4C102C),cream=color(0xFFF3E8),gold=color(0xF5C47F),ink=color(0x361C27)
func rounded(_ r:NSRect,_ c:NSColor,_ rad:CGFloat){c.setFill();NSBezierPath(roundedRect:r,xRadius:rad,yRadius:rad).fill()}
func fit(_ img:NSImage,_ r:NSRect,_ radius:CGFloat){
 let ratio=min(r.width/img.size.width,r.height/img.size.height)
 let target=NSRect(x:r.midX-img.size.width*ratio/2,y:r.midY-img.size.height*ratio/2,width:img.size.width*ratio,height:img.size.height*ratio)
 NSGraphicsContext.saveGraphicsState()
 NSBezierPath(roundedRect:r,xRadius:radius,yRadius:radius).addClip()
 // Original complete frame, only proportional resampling, no crop or filter.
 img.draw(in:target,from:.zero,operation:.sourceOver,fraction:1)
 NSGraphicsContext.restoreGraphicsState()
}
func text(_ s:String,_ r:NSRect,_ fontSize:CGFloat,_ fg:NSColor,_ serif:Bool=false,_ align:NSTextAlignment = .left){
 let p=NSMutableParagraphStyle();p.alignment=align;p.lineBreakMode = .byWordWrapping
 var sz=fontSize
 func attrs()->[NSAttributedString.Key:Any]{[.font:serif ? (NSFont(name:"Georgia-Bold",size:sz) ?? NSFont.systemFont(ofSize:sz,weight:.heavy)) : NSFont.systemFont(ofSize:sz,weight:.heavy),.foregroundColor:fg,.paragraphStyle:p]}
 let str=s as NSString
 func bounds()->NSRect{str.boundingRect(with:NSSize(width:r.width,height:2000),options:[.usesLineFragmentOrigin,.usesFontLeading],attributes:attrs())}
 while bounds().height>r.height && sz>23{sz-=1}
 let b=bounds();let target=NSRect(x:r.minX,y:r.midY-min(b.height,r.height)/2,width:r.width,height:min(b.height+4,r.height))
 str.draw(with:target,options:[.usesLineFragmentOrigin,.usesFontLeading,.truncatesLastVisibleLine],attributes:attrs())
}
func brand(_ x:CGFloat,_ y:CGFloat,_ fg:NSColor){text("BEAUTY BY SZIMI",rect(x,y,440,48),30,fg,false)}
func save(_ i:Int,_ draw:()->Void)throws{
 guard let rep=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:Int(W),pixelsHigh:Int(H),bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0),let ctx=NSGraphicsContext(bitmapImageRep:rep) else{fatalError("Bitmap unavailable")}
 NSGraphicsContext.saveGraphicsState();NSGraphicsContext.current=ctx;ctx.imageInterpolation = .high
 draw();NSGraphicsContext.restoreGraphicsState()
 guard let data=rep.representation(using:.jpeg,properties:[.compressionFactor:0.92]) else{fatalError("JPEG unavailable")}
 try data.write(to:out.appendingPathComponent("brand-\(i).jpg"),options:.withoutOverwriting)
}
try FileManager.default.createDirectory(at:out,withIntermediateDirectories:true)
try save(1){
 NSGradient(starting:deep,ending:berry)?.draw(in:rect(0,0,W,H),angle:15)
 brand(48,46,cream);rounded(rect(48,120,88,7),gold,3)
 text(title,rect(48,148,510,340),86,cream,true)
 text(subtitle,rect(48,520,510,120),39,gold)
 rounded(rect(580,55,662,610),deep,24)
 fit(inputs[0]!,rect(594,69,634,582),17)
}
try save(2){
 NSGradient(starting:cream,ending:color(0xEFC4D1))?.draw(in:rect(0,0,W,H),angle:0)
 rounded(rect(24,46,660,628),ink,28);fit(inputs[1]!,rect(38,60,632,600),21)
 brand(718,58,berry);text(title,rect(716,153,518,360),84,ink)
 rounded(rect(716,547,514,110),berry,18);text(subtitle.isEmpty ? "Beauty by Szimi":subtitle,rect(732,555,482,94),40,cream,false,.center)
}
try save(3){
 deep.setFill();rect(0,0,W,H).fill()
 rounded(rect(35,32,1210,420),ink,22);fit(inputs[2]!,rect(49,46,1182,392),16)
 rounded(rect(35,470,1210,215),cream,22)
 text(title,rect(64,480,1125,139),74,berry,true)
 text(subtitle.isEmpty ? "BEAUTY BY SZIMI":subtitle,rect(67,620,1130,52),30,ink,false)
}
