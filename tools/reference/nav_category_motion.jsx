import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, webDarkTheme, webLightTheme, NavCategoryItem,
  NavSubItem, NavSubItemGroup} from '@fluentui/react-components'
import {NavProvider, NavCategoryProvider, useNavContext_unstable} from '@fluentui/react-nav'

function Section({title, labels, density}) {
  const [open, setOpen] = React.useState(false)
  const context = useNavContext_unstable()
  return <NavProvider value={{...context,density,onRequestNavCategoryItemToggle:()=>setOpen(!open)}}>
    <NavCategoryProvider value={{value:title,open}}>
      <div data-section={title} style={{display:'flex',flexDirection:'column',width:240,
          background:window.dark?'#0a0a0a':'#f0f0f0'}}>
        <NavCategoryItem>{title}</NavCategoryItem>
        <NavSubItemGroup>
          {labels.map(label=><NavSubItem key={label} value={label}>{label}</NavSubItem>)}
        </NavSubItemGroup>
        <div data-tail="" style={{height:12,background:'#4984c7'}}/>
      </div>
    </NavCategoryProvider>
  </NavProvider>
}

createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',alignItems:'flex-start',gap:20,height:'100vh',boxSizing:'border-box',padding:20}}>
    <Section title="Files" labels={['Drafts','Published']} density="medium"/>
    <FluentProvider dir="rtl">
      <Section title="Projects" labels={['Current','Shared','Archive']} density="small"/>
    </FluentProvider>
  </FluentProvider>
)
