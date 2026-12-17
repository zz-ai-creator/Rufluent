import sample from "../gallery/landscape.svg";
import React from "react";
import {createRoot} from "react-dom/client";
import {useCarouselContext_unstable,FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Carousel,CarouselViewport,CarouselSlider,CarouselCard,CarouselNavContainer,CarouselNav,CarouselNavButton,CarouselNavImageButton} from "@fluentui/react-components";
const root=createRoot(document.querySelector("#root"));
function ContextReader(){
 const ctx=useCarouselContext_unstable(value=>value);
 React.useLayoutEffect(()=>{window.carousel=ctx},[ctx]);
 return null;
}
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({playbackChecked,playbackDefault,preserveEvents,interval,draggable=true,scheme,probe,dark,rtl,circular,wide,brand,play,exercise,images,overlay,expanded,cardWidth,groupSize,align,whitespace,elevated})=>{
 if(!preserveEvents)window.events=[];
 window.slideGroups=[];
 const theme=scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme;
 root.render(<FluentProvider theme={theme} dir={rtl?'rtl':'ltr'} style={{height:220}}>
 <Carousel announcement={Array.isArray(cardWidth)?((index,total,groups)=>{window.slideGroups=groups;return "Page "+(index+1)+" of "+total}):undefined} appearance={elevated?"elevated":"flat"} aria-label="Projects" circular={circular} groupSize={groupSize||"auto"} align={align} whitespace={whitespace} draggable={draggable} autoplayInterval={interval??(exercise?1200:30000)} onActiveIndexChange={(_,d)=>events.push(exercise?d.type+d.index:d.index)}
 style={{position:'absolute',left:elevated?-12:20,top:elevated?-12:20,width:360,boxSizing:'content-box'}}>
 {probe&&<ContextReader/>}
 <CarouselViewport><CarouselSlider>{["Design","Assets","Review","Publish",...(cardWidth?["Files","Share","Sync"]:[])].map((s,i)=>
 <CarouselCard key={s} autoSize={!!cardWidth}><div style={{width:Array.isArray(cardWidth)?cardWidth[i]:cardWidth,display:'grid',placeItems:'center',height:overlay?180:112,backgroundColor:[theme.colorNeutralBackground3,theme.colorBrandBackground2,theme.colorPaletteGreenBackground1,theme.colorPaletteYellowBackground1][i%4]}}>{s}</div></CarouselCard>)}</CarouselSlider></CarouselViewport>
 <CarouselNavContainer layout={expanded?'overlay-expanded':overlay?(wide?'overlay-wide':'overlay'):(wide?'inline-wide':'inline')} autoplay={play?{checked:playbackChecked,defaultChecked:playbackDefault,'aria-label':'Playback',onCheckedChange:(_,d)=>events.push(d.checked?'p':'s')}:undefined}>
 <CarouselNav appearance={brand?'brand':undefined}>{i=>images?<CarouselNavImageButton aria-label={"Slide "+i} image={{src:sample}}/>:<CarouselNavButton aria-label={'Slide '+i}/>}</CarouselNav>
 </CarouselNavContainer></Carousel></FluentProvider>);
};
