import Foundation
import Vision
import ImageIO
let url = URL(fileURLWithPath: CommandLine.arguments[1])
guard let src = CGImageSourceCreateWithURL(url as CFURL, nil), let image = CGImageSourceCreateImageAtIndex(src,0,nil) else { exit(2) }
let meta = CGImageSourceCopyPropertiesAtIndex(src,0,nil) as? [String:Any]
let orientation = CGImagePropertyOrientation(rawValue: (meta?[kCGImagePropertyOrientation as String] as? NSNumber)?.uint32Value ?? 1) ?? .up
let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.usesLanguageCorrection = false
let langs = try request.supportedRecognitionLanguages()
request.recognitionLanguages = langs.contains("hu-HU") ? ["hu-HU","en-US"] : ["en-US"]
try VNImageRequestHandler(cgImage:image, orientation:orientation, options:[:]).perform([request])
for item in request.results ?? [] {
 if let best = item.topCandidates(1).first {
 let box = item.boundingBox
 print(box.minX,1-box.midY,box.height,best.confidence,best.string,separator:"\t")
 }
}
