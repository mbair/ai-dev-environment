#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
dest="$1/Contents/Resources"
mkdir -p "$dest"
icons="$(mktemp -d)/SzimiStudio.iconset"
mkdir -p "$icons"
for n in 16 32 128 256 512; do
  for scale in 1 2; do
    suffix=""
    if [ "$scale" = 2 ]; then suffix="@2x"; fi
    sips -z "$((n*scale))" "$((n*scale))" Mac/SzimiStudio.png --out "$icons/icon_${n}x${n}${suffix}.png" >/dev/null
  done
done
perl -e '
my ($dir,$out)=@ARGV;
my $body="";
for my $tag(qw(icp4 ic11 icp5 ic12 ic07 ic13 ic08 ic14 ic09 ic10)){
 my $size=(16,16,32,32,128,128,256,256,512,512)[$i++];
 my $suffix=$i%2 ? "" : "\@2x";
 open my $f,"<:raw","$dir/icon_${size}x$size$suffix.png" or die $!;
 local $/;my $data=<$f>;
 $body.=pack("a4N",$tag,length($data)+8).$data;
}
open my $f,">:raw",$out or die $!;
print $f pack("a4N","icns",length($body)+8),$body;
' "$icons" "$dest/SzimiStudio.icns"
