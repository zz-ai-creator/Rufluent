import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider, ColorArea, ColorPicker, ColorSlider, AlphaSlider} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
import {themes} from './gallery-themes.js';
function Demo({scheme,dark,rtl,square,width=320,height=300}){
 const [color,set]=React.useState({h:216,s:.65,v:.8,a:.42});
 window.current=color;
 return <FluentProvider theme={themes[scheme>=0?scheme:dark?1:0]} dir={rtl?'rtl':'ltr'} style={{height:440}}>
 <ColorPicker color={color} onColorChange={(_,d)=>{window.count++;set(d.color)}} shape={square?'square':'rounded'}
 style={{position:'absolute',top:40,left:40,width}}>
 <ColorArea style={{height}} inputX={{'aria-label':'Saturation'}} inputY={{'aria-label':'Value'}}/>
 <ColorSlider aria-label="Hue"/>
 <AlphaSlider aria-label="Alpha"/>
 </ColorPicker></FluentProvider>
}
window.show=o=>{window.count=0;flushSync(()=>root.render(<Demo {...o}/>))};
