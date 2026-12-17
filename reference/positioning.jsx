import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,PositioningConfigurationProvider,usePositioning} from '@fluentui/react-components';
function Pair({c}){
 const {targetRef,containerRef}=usePositioning({
  position:['below','above','before','after'][c.side],
  align:['center','start','end','top','bottom'][c.alignment]
 });
 return <>
  <div ref={targetRef} style={{position:'absolute',left:c.ax,top:c.ay,width:96,height:32}}/>
  <div ref={containerRef} className="panel" data-id={c.id} style={{position:'absolute',height:64}}/>
 </>;
}
window.show=cases=>createRoot(document.querySelector('#root')).render(<>
 {cases.map(c=><FluentProvider key={c.id} dir={c.reverse?'rtl':'ltr'} theme={webLightTheme}>
  <PositioningConfigurationProvider value={({options})=>({...options,
   pinned:c.pinned,coverTarget:c.cover,matchTargetSize:c.match,overflowBoundaryPadding:c.pad,
   offset:{mainAxis:c.gap,crossAxis:c.delta}
  })}><Pair c={c}/></PositioningConfigurationProvider>
 </FluentProvider>)}
</>);
