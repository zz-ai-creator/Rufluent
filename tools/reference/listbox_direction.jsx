import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button,FluentProvider,Listbox,Option,OptionGroup,webDarkTheme,webLightTheme} from '@fluentui/react-components'

function Choices({dir}){
  return <div dir={dir} style={{display:'flex',flexDirection:'column',gap:16,width:312}}>
    <Listbox aria-label="Projects" defaultSelectedOptions={['B']}>
      <OptionGroup label="Active projects">
        <Option value="A">Design plan</Option>
        <Option value="B">Quarterly planning and implementation notes</Option>
      </OptionGroup>
      <OptionGroup label="Archive (2025)">
        <Option value="C">Release 3 (עברית)</Option>
        <Option value="D" disabled>Private</Option>
      </OptionGroup>
    </Listbox>
    <Listbox aria-label="Notifications" multiselect defaultSelectedOptions={['I','S']}>
      <OptionGroup label="Inbox">
        <Option value="I">Important</Option>
        <Option value="S" disabled>System updates</Option>
      </OptionGroup>
      <Option value="R">Review pending changes and new requests</Option>
      <Option value="L">Local (2026)</Option>
    </Listbox>
  </div>
}

function Page(){
  const [rtl, reverse]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
      style={{height:'100vh',boxSizing:'border-box',display:'flex',flexDirection:'column',gap:16,padding:20}}>
    <div style={{display:'flex'}}><Button onClick={()=>reverse(!rtl)}>Reverse</Button></div>
    <FluentProvider dir={rtl?'rtl':'ltr'} style={{display:'flex',gap:24,alignItems:'flex-start'}}>
      <Choices/><Choices dir="ltr"/><Choices dir="rtl"/>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
