import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,SwatchPicker,ColorSwatch,ImageSwatch,EmptySwatch} from '@fluentui/react-components';
import src from '../gallery/landscape.svg';
const root=createRoot(document.getElementById('root'));
function Demo({dark,rtl,size}){
 const [value,setValue]=React.useState('Red');
 return <FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'} style={{height:240}}>
 {['square','rounded','circular'].map((shape,i)=>
 <SwatchPicker key={shape} aria-label={shape} size={size} shape={shape} spacing={i===1?'small':'medium'}
 style={{position:'absolute',left:20,top:20+64*i,right:20}}
 selectedValue={value} onSelectionChange={(_,d)=>{events.push(d.selectedValue);setValue(d.selectedValue)}}>
 <ColorSwatch aria-label="Red" value="Red" color="#ca324a"/>
 <ColorSwatch aria-label="Blue" value="Blue" color="#4674bb" disabled/>
 <ColorSwatch aria-label="Green" value="Green" color="#218c5b"/>
 <ImageSwatch aria-label="Lake" value="Lake" src={'data:image/svg+xml;base64,'+src}/>
 <EmptySwatch/>
 </SwatchPicker>)}</FluentProvider>;
}
window.show=o=>{
 window.events=[];flushSync(()=>root.render(<Demo {...o}/>));
 return [...document.querySelectorAll('button,.fui-EmptySwatch')].map(el=>{
 const {x,y,width,height}=el.getBoundingClientRect();
 return [el.ariaLabel||el.textContent,x,y,width,height];
 });
};
