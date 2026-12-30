import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  Button, Tag, InteractionTag, InteractionTagPrimary, InteractionTagSecondary, FluentProvider, webDarkTheme, webLightTheme,
} from '@fluentui/react-components'

const stack={display:'flex',flexDirection:'column'}
function Tags(){
  return <div data-group="" style={{...stack,alignItems:'flex-start',width:300,gap:12}}>
    <Tag>Plain</Tag>
    <Tag appearance="outline" shape="circular">Design</Tag>
    <Tag secondaryText="Review">People</Tag>
    <Tag dismissible>Delete</Tag>
    <Tag dismissible secondaryText="Notes">Details</Tag>
    <Tag dismissible appearance="outline" shape="circular">Outline</Tag>
    <Tag dismissible disabled>Locked</Tag>
    <Tag dismissible selected>Marked</Tag>
    <Tag dismissible appearance="brand">Brand</Tag>
    <Tag dismissible size="small" appearance="outline">Small</Tag>
    <Tag dismissible size="extra-small" shape="circular">Compact</Tag>
    <InteractionTag>
      <InteractionTagPrimary>Open</InteractionTagPrimary>
    </InteractionTag>
    <InteractionTag>
      <InteractionTagPrimary hasSecondaryAction>Print</InteractionTagPrimary>
      <InteractionTagSecondary aria-label="Remove"/>
    </InteractionTag>
    <InteractionTag appearance="outline" shape="circular">
      <InteractionTagPrimary hasSecondaryAction>Rename</InteractionTagPrimary>
      <InteractionTagSecondary aria-label="Remove"/>
    </InteractionTag>
    <InteractionTag selected>
      <InteractionTagPrimary hasSecondaryAction>Share</InteractionTagPrimary>
      <InteractionTagSecondary aria-label="Remove"/>
    </InteractionTag>
    <InteractionTag disabled>
      <InteractionTagPrimary hasSecondaryAction>Block</InteractionTagPrimary>
      <InteractionTagSecondary aria-label="Remove"/>
    </InteractionTag>
    <InteractionTag size="small">
      <InteractionTagPrimary hasSecondaryAction>Filter</InteractionTagPrimary>
      <InteractionTagSecondary aria-label="Remove"/>
    </InteractionTag>
    <InteractionTag size="extra-small">
      <InteractionTagPrimary hasSecondaryAction>Clear</InteractionTagPrimary>
      <InteractionTagSecondary aria-label="Remove"/>
    </InteractionTag>
  </div>
}
function Samples(){
  const [rtl,reverse]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{...stack,gap:16,padding:20,boxSizing:'border-box',height:'100vh'}}>
    <div style={{display:'flex'}}><Button onClick={()=>reverse(!rtl)}>Reverse</Button></div>
    <FluentProvider dir={rtl?'rtl':'ltr'} style={{display:'flex',gap:24,alignItems:'flex-start'}}>
      <Tags/>
      <div dir="ltr"><Tags/></div>
      <div dir="rtl"><Tags/></div>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Samples/>)
