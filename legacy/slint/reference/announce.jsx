import React from 'react';
import {createRoot} from 'react-dom/client';
import {AriaLiveAnnouncer,useAnnounce,FluentProvider,webLightTheme} from '@fluentui/react-components';
function Child(){
 const {announce}=useAnnounce();
 React.useEffect(()=>{window.send=items=>items.forEach(({message,...options})=>announce(message,options))},[announce]);
 return null;
}
createRoot(document.querySelector('#root')).render(<FluentProvider theme={webLightTheme}><AriaLiveAnnouncer><Child/></AriaLiveAnnouncer></FluentProvider>);
