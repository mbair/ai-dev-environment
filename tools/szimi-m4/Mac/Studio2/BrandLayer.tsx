import React from 'react';
import {registerRoot,Composition,AbsoluteFill,Audio,Sequence,staticFile} from 'remotion';
import {OpeningCard} from './OpeningCard';
import {ThankYouCard} from './ThankYouCard';
import {PriceTag} from './PriceTag';
import {SubscribeOverlay} from './SubscribeOverlay';
import {Camera02Frame} from './Camera02Frame';
import {OffthreadVideo} from 'remotion';

type Card={from:number;duration:number;name:string;price:string;detail:string};
type Overhead={from:number;duration:number;file:string;start:number;ratio:number};
type Props={
 duration:number;
 opening?:{from:number;title:[string,string];slips:[[string,string],[string,string]]}|null;
 prices:Card[];
 ctas:number[];
 overhead:Overhead[];
 closing?:number|null;
};
const Canvas:React.FC<React.PropsWithChildren>=({children})=><div style={{position:'absolute',width:1920,height:1080,transform:'scale(2)',transformOrigin:'top left'}}>{children}</div>;
const Sfx:React.FC<{name:string;volume:number}>=({name,volume})=><Audio src={staticFile('sfx/'+name+'.mp3')} volume={volume}/>;
const Layer:React.FC<Props> = ({opening,prices,ctas,overhead,closing})=><AbsoluteFill style={{background:'transparent'}}>
 {opening&&<Sequence from={opening.from} durationInFrames={300}><Canvas><OpeningCard title={opening.title} slips={opening.slips} kicker="BEAUTY BY SZIMI" badge="01" withBackground={false} withAudio={true}/></Canvas></Sequence>}
 {overhead.map((h,i)=><Sequence key={i} from={h.from} durationInFrames={h.duration}>
  <div style={{position:'absolute',left:84,top:84}}><Camera02Frame width={876} aspectRatio={h.ratio} timecodeStartSeconds={h.start/60}><OffthreadVideo src={staticFile(h.file)} startFrom={h.start} muted toneMapped={false} style={{width:'100%',height:'100%',objectFit:'contain'}} /></Camera02Frame></div>
  <Sfx name="whoosh-short" volume={.12}/><Sequence from={Math.max(0,h.duration-27)}><Sfx name="whoosh-short-reverse" volume={.10}/></Sequence>
 </Sequence>)}
 {prices.map((p,i)=><Sequence key={i} from={p.from} durationInFrames={p.duration}><PriceTag productName={p.name} price={p.price} detail={p.detail} productFontSize={p.name.length>40?25:28} priceFontSize={84} detailFontSize={20}/><Sfx name="whoosh-short" volume={.10}/><Sequence from={p.duration-27}><Sfx name="whoosh-short-reverse" volume={.08}/></Sequence></Sequence>)}
 {ctas.map((from,i)=><Sequence key={i} from={from} durationInFrames={360}><Canvas><SubscribeOverlay/></Canvas>
  <Sequence from={28}><Sfx name="whoosh-short" volume={.3}/></Sequence><Sequence from={120}><Sfx name="click" volume={.45}/></Sequence><Sequence from={204}><Sfx name="chime" volume={.48}/></Sequence><Sequence from={300}><Sfx name="whoosh-short-reverse" volume={.3}/></Sequence>
 </Sequence>)}
 {typeof closing==='number'&&<Sequence from={closing} durationInFrames={360}><Canvas><ThankYouCard/></Canvas><Sfx name="whoosh-short" volume={.12}/></Sequence>}
</AbsoluteFill>;
// Catalog is explicitly synthetic, not an actual shopping receipt or episode.
const sample:Props={duration:1380,opening:{from:0,title:['Technikai','grafikapróba'],slips:[['TESZT','Nem éles'],['MINTA','Fiktív ár']]},prices:[{from:300,duration:360,name:'Technikai minta',price:'999',detail:'Fiktív ár · csak próba'}],ctas:[660],overhead:[],closing:1020};
const Sample:React.FC<Props>=p=><AbsoluteFill style={{backgroundColor:'#453b36'}}><Layer {...p}/></AbsoluteFill>;
type TrialProps=Props & {bodyFrames:number;hookFrames:number;introFrames:number;teaser?:boolean;hookStartFrame?:number};
const trialDefaults:TrialProps={...sample,duration:3600,bodyFrames:2940,hookFrames:240,introFrames:300,opening:undefined,prices:[],ctas:[],overhead:[],closing:3240};
const Trial:React.FC<TrialProps>=p=><AbsoluteFill style={{background:'#453b36'}}>
 <Sequence from={0} durationInFrames={p.hookFrames}><OffthreadVideo src={staticFile('body.mp4')} startFrom={p.hookStartFrame??0} style={{width:'100%',height:'100%',objectFit:'contain'}} /></Sequence>
 <Sequence from={p.hookFrames} durationInFrames={p.introFrames}><OffthreadVideo src={staticFile('intro.mp4')} volume={.55} style={{width:'100%',height:'100%',objectFit:'contain'}} /></Sequence>
 <Sequence from={p.hookFrames+p.introFrames} durationInFrames={p.teaser?p.bodyFrames:p.bodyFrames-p.hookFrames}><OffthreadVideo src={staticFile('body.mp4')} startFrom={p.teaser?0:p.hookFrames} style={{width:'100%',height:'100%',objectFit:'contain'}} /></Sequence>
 <Layer {...p}/>
 <div style={{position:'absolute',top:20,left:24,padding:'12px 22px',borderRadius:10,background:'rgba(30,24,24,.75)',color:'white',fontSize:34,fontFamily:'Arial'}}>FEJLESZTŐI PRÓBA · NEM PUBLIKÁLHATÓ</div>
</AbsoluteFill>;
registerRoot(()=> <>
 <Composition id="StudioBrandTrial" component={Trial} defaultProps={trialDefaults} calculateMetadata={({props})=>({durationInFrames:props.duration})} durationInFrames={trialDefaults.duration} width={3840} height={2160} fps={60}/>
 <Composition id="StudioBrandLayer" component={Layer} defaultProps={sample} calculateMetadata={({props})=>({durationInFrames:props.duration})} durationInFrames={sample.duration} width={3840} height={2160} fps={60}/>
 <Composition id="StudioBrandSample" component={Sample} defaultProps={sample} durationInFrames={sample.duration} width={3840} height={2160} fps={60}/>
</>);
