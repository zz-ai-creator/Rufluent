import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,MessageBarGroup,MessageBar,MessageBarTitle,MessageBarBody,MessageBarActions,Button} from '@fluentui/react-components';
import {DismissRegular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
function Group({dark,both}){
 const [hidden,set]=React.useState([]);
 return <FluentProvider theme={dark?webDarkTheme:webLightTheme} style={{height:232}}>
 <MessageBarGroup animate={both?'both':'exit-only'} style={{position:'absolute',left:20,top:48,width:440}}>
 {['Saved','Review','Failed'].map((title,i)=>hidden.includes(i)?null:
 <MessageBar key={title} intent={['success','warning','error'][i]}>
 <MessageBarBody><MessageBarTitle>{title}</MessageBarTitle>Project settings</MessageBarBody>
 <MessageBarActions containerAction={<Button aria-label="Close" appearance="subtle" icon={<DismissRegular/>} onClick={()=>set(old=>[...old,i])}/>}/>
 </MessageBar>)}
 </MessageBarGroup>
 <Button style={{position:'absolute',top:180,left:20}} onClick={()=>set([])}>Restore</Button>
 </FluentProvider>
}
window.show=o=>flushSync(()=>root.render(<Group {...o}/>));
