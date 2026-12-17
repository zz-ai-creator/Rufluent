import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,SpinButton} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
function Demo({dark,rtl,upper=50,lower=-2,unbounded=false}){
 const [v,set]=React.useState(null);
 return <FluentProvider dir={rtl?'rtl':'ltr'} theme={dark?webDarkTheme:webLightTheme} style={{height:252}}>
 {['Minimum','No minimum','Units','Rejected','Accepted','Exponent','Invalid','Zero'].map((label,i)=>
 <SpinButton key={i} aria-label={label} style={{position:'absolute',left:20+i%2*210,top:20+Math.floor(i/2)*56,width:168}}
 min={i===1?undefined:i===7?0:unbounded?undefined:lower} max={unbounded?undefined:upper} step={0.5} stepPage={3} precision={2}
 {...(i===3?{value:8,displayValue:'8 px'}:i===4?{value:v,displayValue:v===null?'Auto':v+' px'}:{defaultValue:[0,1,7].includes(i)?null:1})}
 onChange={(_,d)=>{events.push(i+'='+String(d.value??d.displayValue));if(i===4)set(d.value??parseFloat(d.displayValue))}}/>)}
 </FluentProvider>;
}
window.show=o=>{window.events=[];flushSync(()=>root.render(<Demo {...o}/>))};
