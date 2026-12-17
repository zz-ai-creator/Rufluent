import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,SwatchPicker,SwatchPickerRow,ColorSwatch,ImageSwatch,EmptySwatch} from '@fluentui/react-components';
import src from '../gallery/landscape.svg';
import variants from '../tokens/variants.json';
const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
const root=createRoot(document.getElementById('root'));
function Demo({dark,rtl,size,scheme=+dark,tab=false}){
 const [value,setValue]=React.useState('Red');
 return <FluentProvider theme={themes[scheme]} dir={rtl?'rtl':'ltr'} style={{height:240}}>
 <SwatchPicker focusMode={tab?"tab":"arrow"} layout="grid" aria-label="Palette" size={size} shape="rounded" spacing={size==='small'?'small':'medium'}
 style={{position:'absolute',left:20,top:20,right:20}}
 selectedValue={value} onSelectionChange={(_,d)=>{events.push(d.selectedValue);setValue(d.selectedValue)}}>
 <SwatchPickerRow>
 <ColorSwatch aria-label="Red" value="Red" color="#ca324a"/>
 <ColorSwatch aria-label="Blue" value="Blue" color="#4674bb" disabled/>
 <ColorSwatch aria-label="Green" value="Green" color="#218c5b"/>
 <ImageSwatch aria-label="Lake" value="Lake" src={'data:image/svg+xml;base64,'+src}/>
 </SwatchPickerRow>
 <SwatchPickerRow>
 <ColorSwatch aria-label="Gold" value="Gold" color="#d6ad12"/>
 <ColorSwatch aria-label="Pink" value="Pink" color="#d77cab"/>
 <ColorSwatch aria-label="Gray" value="Gray" color="#777" disabled/>
 <ColorSwatch aria-label="Mint" value="Mint" color="#58ca9b"/>
 </SwatchPickerRow>
 <SwatchPickerRow>
 <ColorSwatch aria-label="Orange" value="Orange" color="#dc7332"/>
 <EmptySwatch aria-label="Empty"/>
 <ColorSwatch aria-label="Purple" value="Purple" color="#7d4cb1"/>
 </SwatchPickerRow>
 </SwatchPicker></FluentProvider>;
}
window.show=o=>{
 window.events=[];flushSync(()=>root.render(<Demo key={o.id} {...o}/>));
 return [...document.querySelectorAll('button,.fui-EmptySwatch')].map(el=>{
 const {x,y,width,height}=el.getBoundingClientRect();
 return [el.ariaLabel||el.textContent,x,y,width,height];
 });
};
