import AppKit
import CoreImage
import Vision
// Reusable local compositor. Source photos are never retouched, generated or overwritten.
let args = CommandLine.arguments
guard args.count >= 3 else {fatalError("thumbnail_compositor.swift <source-dir> <destination-dir> [optional-background]")}
let source=URL(fileURLWithPath:args[1]), dest=URL(fileURLWithPath:args[2])
let W:CGFloat=1280,H:CGFloat=720
func rect(_ x:CGFloat,_ y:CGFloat,_ w:CGFloat,_ h:CGFloat)->NSRect{NSRect(x:x,y:H-y-h,width:w,height:h)}
func color(_ hex:UInt32)->NSColor{NSColor(srgbRed:CGFloat((hex>>16)&255)/255,green:CGFloat((hex>>8)&255)/255,blue:CGFloat(hex&255)/255,alpha:1)}
let ivory=color(0xFFF5E7), cherry=color(0x910B36), deep=color(0x4C0924), blush=color(0xF5C9D2), espresso=color(0x462732), white=NSColor.white
func round(_ r:NSRect,_ c:NSColor,_ rad:CGFloat=22){c.setFill();NSBezierPath(roundedRect:r,xRadius:rad,yRadius:rad).fill()}
func gradient(_ a:NSColor,_ b:NSColor,_ r:NSRect,_ angle:CGFloat=0){NSGradient(starting:a,ending:b)?.draw(in:r,angle:angle)}
func text(_ s:String,_ x:CGFloat,_ y:CGFloat,_ w:CGFloat,_ h:CGFloat,_ size:CGFloat,_ font:String,_ c:NSColor,align:NSTextAlignment = .left,stroke:NSColor?=nil){
 let p=NSMutableParagraphStyle();p.alignment=align
 var n=size
 var f=NSFont(name:font,size:n) ?? NSFont.systemFont(ofSize:n,weight:.heavy)
 while (s as NSString).size(withAttributes:[.font:f]).width>w-4 && n>12{n-=1;f=NSFont(name:font,size:n) ?? NSFont.systemFont(ofSize:n,weight:.heavy)}
 var a:[NSAttributedString.Key:Any]=[.font:f,.foregroundColor:c,.paragraphStyle:p]
 if let stroke=stroke{a[.strokeColor]=stroke;a[.strokeWidth] = -3.0}
 let line=(s as NSString).size(withAttributes:a).height
 (s as NSString).draw(in:rect(x,y+(h-line)/2,w,line+3),withAttributes:a)
}
func load(_ name:String)->NSImage{guard let x=NSImage(contentsOf:source.appendingPathComponent(name+".jpg")) else{fatalError("Missing source "+name)};return x}
func crop(_ im:NSImage,_ r:NSRect,_ focus:CGFloat=0.43,_ zoom:CGFloat=1,_ top:CGFloat=0.0, rounded:CGFloat=0){
 let iw=im.size.width,ih=im.size.height
 var sh=ih/zoom, sw=sh*r.width/r.height
 if sw>iw{sw=iw;sh=sw*r.height/r.width}
 let sx=max(0,min(iw-sw,iw*focus-sw/2));let sy=max(0,min(ih-sh,ih-sh-top*ih))
 NSGraphicsContext.saveGraphicsState()
 if rounded>0{NSBezierPath(roundedRect:r,xRadius:rounded,yRadius:rounded).addClip()}
 im.draw(in:r,from:NSRect(x:sx,y:sy,width:sw,height:sh),operation:.sourceOver,fraction:1)
 NSGraphicsContext.restoreGraphicsState()
}
func sparkle(_ x:CGFloat,_ y:CGFloat,_ size:CGFloat,_ c:NSColor){
 let p=NSBezierPath(), yy=H-y
 p.move(to:NSPoint(x:x,y:yy+size));p.line(to:NSPoint(x:x+size*0.19,y:yy+size*0.19));p.line(to:NSPoint(x:x+size,y:yy));p.line(to:NSPoint(x:x+size*0.19,y:yy-size*0.19));p.line(to:NSPoint(x:x,y:yy-size));p.line(to:NSPoint(x:x-size*0.19,y:yy-size*0.19));p.line(to:NSPoint(x:x-size,y:yy));p.line(to:NSPoint(x:x-size*0.19,y:yy+size*0.19));p.close();c.setFill();p.fill()
}
func label(_ x:CGFloat,_ y:CGFloat,_ w:CGFloat,_ title:String,_ c:NSColor,_ fg:NSColor){round(rect(x,y,w,54),c,13);text(title,x+10,y,w-20,54,30,"AvenirNext-DemiBold",fg,align:.center)}
func save(_ name:String,_ block:()->Void){
 let im=NSImage(size:NSSize(width:W,height:H));im.lockFocus();NSGraphicsContext.current?.imageInterpolation = .high;block();im.unlockFocus()
 guard let t=im.tiffRepresentation,let rep=NSBitmapImageRep(data:t),let data=rep.representation(using:.jpeg,properties:[.compressionFactor:0.91]) else{fatalError("JPEG failed")}
 try! data.write(to:dest.appendingPathComponent(name+".jpg"),options:.atomic)
 print(name,rep.pixelsWide,rep.pixelsHigh,data.count)
}
let smile=load("mosoly"), product=load("dm"), chips=load("chips"), hero=load("hero")
let gold=color(0xF4C879)
try FileManager.default.createDirectory(at:dest,withIntermediateDirectories:true)
save("A-Markahu"){
 gradient(deep,cherry,rect(0,0,W,H),18)
 if args.count>3,let bg=NSImage(contentsOfFile:args[3]){crop(bg,rect(0,0,W,H),0.5)}
 // Deep red backing ensures lettering contrasts even on a light decorative background.
 let p=NSBezierPath();p.move(to:NSPoint(x:0,y:0));p.line(to:NSPoint(x:680,y:0));p.line(to:NSPoint(x:750,y:720));p.line(to:NSPoint(x:0,y:720));p.close();deep.withAlphaComponent(0.75).setFill();p.fill()
 crop(hero,rect(666,0,614,720),0.42,1.02)
 // Narrow festive seam.
 let seam=NSBezierPath();seam.move(to:NSPoint(x:670,y:0));seam.line(to:NSPoint(x:670,y:720));seam.lineWidth=7;gold.setStroke();seam.stroke()
 label(204,49,300,"TESCO  +  dm",ivory,cherry)
 sparkle(624,73,25,gold);sparkle(589,112,12,gold)
 text("KARÁCSONYI",44,128,584,115,91,"Georgia-Bold",ivory)
 text("BEVÁSÁRLÁS",44,245,584,115,91,"Georgia-Bold",ivory)
 text("20 000 Ft",45,402,590,158,132,"AvenirNext-Heavy",gold)
 text("ELÉG VOLT?",48,560,580,105,73,"AvenirNext-Heavy",white)
}
save("B-Figyelemfelkelto"){
 gradient(color(0xFBE5D8),color(0xE9A3AF),rect(0,0,W,H),-32)
 // Full-resolution original photograph - no generative alteration.
 round(rect(14,15,614,690),white,35)
 crop(product,rect(24,25,594,670),0.46,1.00,0,rounded:28)
 label(672,36,255,"TESCO + dm",cherry,white)
 sparkle(1192,66,34,cherry);sparkle(1142,104,13,cherry)
 text("ELÉG VOLT",650,119,603,105,91,"AvenirNext-Heavy",deep)
 text("20 000",647,213,620,194,179,"AvenirNext-Heavy",cherry,stroke:ivory)
 text("FORINT?!",651,403,599,134,119,"AvenirNext-Heavy",deep,stroke:ivory)
 round(rect(674,568,550,100),ivory,25)
 text("KARÁCSONYI HAUL",686,575,526,85,54,"AvenirNext-HeavyItalic",cherry,align:.center)
}
save("C-Kreativ"){
 gradient(color(0xFFF2E5),blush,rect(0,0,W,H),-20)
 round(rect(32,28,508,664),white,32)
 crop(smile,rect(42,38,488,644),0.43,1.40,0,rounded:24)
 text("Karácsonyi",568,26,680,108,98,"Georgia-BoldItalic",cherry)
 text("TESCO & dm HAUL",572,140,670,77,66,"AvenirNext-Heavy",deep)
 sparkle(1198,64,23,cherry)
 // A second original frame, like the product-collage treatment of the channel's dm thumbnails.
 round(rect(562,241,686,275),white,24)
 crop(hero,rect(572,251,666,255),0.42,1.00,0.0,rounded:17)
 round(rect(560,543,688,126),cherry,28)
 text("20 000 Ft • ELÉG VOLT?",575,557,658,95,71,"AvenirNext-Heavy",white,align:.center)
}
