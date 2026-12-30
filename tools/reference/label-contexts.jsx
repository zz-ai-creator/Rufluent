import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,MessageBarContextProvider,MessageBarTitle,MenuGroupContextProvider,MenuGroupHeader} from '@fluentui/react-components'
function Page(){
  const [changed,toggle]=React.useReducer(v=>!v,false)
  const titleId=changed?'saved':'pending'
  const headerId=changed?'share':'edit'
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:20,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:12}}>
      <Button onClick={toggle}>Change mode</Button>
      <div id="notice" role="group" aria-labelledby={titleId} style={{width:300,display:'flex',alignItems:'center',gap:12}}>
        <MessageBarContextProvider value={{titleId,layout:'singleline'}}>
          <MessageBarTitle>{changed?'Saved':'Pending'}</MessageBarTitle>
        </MessageBarContextProvider>
        <Button>Details</Button>
      </div>
      <div id="commands" role="group" aria-labelledby={headerId} style={{width:300,display:'flex',flexDirection:'column'}}>
        <MenuGroupContextProvider value={{headerId}}>
          <MenuGroupHeader>{changed?'Sharing':'Editing'}</MenuGroupHeader>
        </MenuGroupContextProvider>
        <Button>Open</Button>
      </div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
