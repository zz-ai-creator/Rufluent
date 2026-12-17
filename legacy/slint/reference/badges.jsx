import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,Badge,CounterBadge,PresenceBadge} from '@fluentui/react-components';
import {CheckmarkRegular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
const sizes=['tiny','extra-small','small','medium','large','extra-large'];
const colors=['brand','danger','important','informative','severe','subtle','success','warning'];
const statuses=['available','away','blocked','busy','do-not-disturb','offline','out-of-office','unknown'];
function cell(i,j,child){return <div key={i+'-'+j} style={{position:'absolute',left:16+i*110,top:12+j*44,display:'flex'}}>{child}</div>}
window.show=(dark=false,shape='circular',outOfOffice=false)=>root.render(
 <FluentProvider theme={dark?webDarkTheme:webLightTheme} style={{height:752}}>
 {['filled','ghost','outline','tint'].map((appearance,j)=>colors.map((color,i)=>cell(i,j,<Badge {...{appearance,color,shape}}>New</Badge>)))}
 {sizes.map((size,j)=>statuses.map((status,i)=>cell(i,j+4,<PresenceBadge {...{size,status,outOfOffice}}/>)))}
 {sizes.map((size,j)=>[<Badge shape={shape} size={size} color="brand">{j<2?'':'New'}</Badge>,
 <Badge shape={shape} size={size} color="success" icon={<CheckmarkRegular/>}/>,
 <Badge shape={shape} size={size} color="informative" icon={<CheckmarkRegular/>} iconPosition={outOfOffice?'after':'before'}>{j<2?'':'Done'}</Badge>,
 <CounterBadge size={size} count={7}/>,<CounterBadge size={size} count={0} showZero/>,<CounterBadge size={size} count={0}/>,<CounterBadge size={size} count={43} dot/>,<CounterBadge size={size} count={120} color="danger"/>].map((node,i)=>cell(i,j+10,node)))}
 </FluentProvider>);
show();

window.counters=cases=>root.render(<FluentProvider theme={webLightTheme}>
 {cases.map((props,i)=><CounterBadge key={i} {...props}/>)}
</FluentProvider>);
