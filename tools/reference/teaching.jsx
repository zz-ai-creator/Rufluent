import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,TeachingPopover,TeachingPopoverTrigger,
  TeachingPopoverSurface,TeachingPopoverHeader,TeachingPopoverTitle,TeachingPopoverBody,
  TeachingPopoverFooter} from '@fluentui/react-components'

function Page() {
  const [history,append]=React.useReducer((s,x)=>s+x,'')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',padding:'240px 0 0',flexDirection:'column',gap:24,alignItems:'center'}}>
      <TeachingPopover appearance={window.brand?'brand':undefined}
        onOpenChange={(_,d)=>append(d.open?'+':'-')}>
        <TeachingPopoverTrigger disableButtonEnhancement><Button>Learn more</Button></TeachingPopoverTrigger>
        <TeachingPopoverSurface aria-label="Sharing tips">
          <TeachingPopoverHeader dismissButton={{'aria-label':'Dismiss'}}>Sharing</TeachingPopoverHeader>
          <TeachingPopoverBody>
            <TeachingPopoverTitle>Share a draft</TeachingPopoverTitle>
            Invite a reviewer before publishing.
          </TeachingPopoverBody>
          <TeachingPopoverFooter secondary={{children:'Later',onClick:()=>append('L')}}
            primary={{children:'Try it',onClick:()=>append('T')}}/>
        </TeachingPopoverSurface>
      </TeachingPopover>
      <Button>After</Button>
      <span id="log">History {history}.</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
