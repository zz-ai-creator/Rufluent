import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider, webLightTheme, webDarkTheme, ColorPicker, ColorSlider, AlphaSlider} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
function Demo({dark,rtl,vertical,square,step}){
 const [color,set]=React.useState({h:216,s:.65,v:.8,a:.42});
 window.current=color;
 return <FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'} style={{height:360}}>
 <ColorPicker color={color} onColorChange={(e,d)=>{window.channelEvents.push([e.type,e.nativeEvent.type,e.target.value,d.color]);window.count++;set(d.color)}} shape={square?'square':'rounded'}
 style={{position:'absolute',top:40,left:40,width:320,...(vertical?{flexDirection:'row',gap:32}:{})}}>
 {['hue','saturation','value'].map(channel=><ColorSlider step={step} key={channel} aria-label={channel} channel={channel} vertical={vertical}/>)}
 <AlphaSlider step={step} aria-label="alpha" vertical={vertical}/>
 <AlphaSlider step={step} aria-label="transparency" vertical={vertical} transparency/>
 </ColorPicker></FluentProvider>
}
window.show=o=>{window.channelEvents=[];window.count=0;flushSync(()=>root.render(<Demo {...o}/>))};
