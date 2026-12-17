import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,teamsHighContrastTheme,Button,ToggleButton} from '@fluentui/react-components';

const root=createRoot(document.getElementById('root'));
function Fixture({mode,scheme,size}){
  const theme=[webLightTheme,webDarkTheme,teamsHighContrastTheme][scheme];
  const top=[28,24,20][size];
  const scale=['small','medium','large'][size];
  const [confirmed,setConfirmed]=React.useState(false);
  const pending=React.useRef(false),veto=React.useRef(false);
  const [phase,setPhase]=React.useState(0);
  const toggle=mode!==0&&mode!==6;
  const Target=toggle?ToggleButton:Button;
  const props=mode===2?{defaultChecked:true}:mode===3||mode===5?{checked:confirmed}:{};
  function save(e){
    if(!toggle){window.trace+='A';return}
    const checked=e.currentTarget.getAttribute('aria-pressed')==='true';
    window.trace+=checked?'A1':'A0';
    if(mode===4 && (veto.current=!veto.current)){e.preventDefault();return}
    pending.current=!checked;
    window.trace+=pending.current?'T1':'T0';
    if(mode===5)setConfirmed(pending.current);
  }
  return <FluentProvider theme={theme} style={{width:360,height:80}}>
    {mode>=6&&<div style={{position:'absolute',left:0,top:0,width:100,height:20}}
      onMouseDown={e=>e.preventDefault()} onClick={()=>setPhase(v=>(v+1)%3)}/>}
    <Target {...props} disabledFocusable={phase===1} disabled={phase===2} size={scale} style={{position:'absolute',left:16,top}} onClick={save}>Save</Target>
    <Button size={scale} style={{position:'absolute',left:132,top}} disabledFocusable onClick={()=>window.trace+='B'}>Skip</Button>
    <Button size={scale} style={{position:'absolute',left:248,top}} onClick={()=>{
      window.trace+='C';
      if(mode===3)setConfirmed(pending.current);
    }}>Next</Button>
  </FluentProvider>;
}
window.show=config=>{
  window.trace='';
  flushSync(()=>root.render(<Fixture {...config}/>));
};
