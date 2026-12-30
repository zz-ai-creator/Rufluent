import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,TabList,Tab,webDarkTheme,webLightTheme} from '@fluentui/react-components'

function Tabs(){
  const [history,setHistory]=React.useState('')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:12,padding:16,height:320,boxSizing:'border-box'}}>
    {[['Home','Locked','Files'],['News','Tasks','Plans'],['Daily','Weekly','Monthly']].map((row,i)=>
      <TabList appearance={window.skins?.[i]} key={i} aria-label={['Workspace','Sections','Interval'][i]} size={['small','medium','large'][i]}
        vertical={i===2} selectTabOnFocus={i===1} defaultSelectedValue={row[0]}
        selectedValue={i===2&&!window.motion?'Daily':undefined} onTabSelect={(_,d)=>setHistory(s=>s+d.value[0])}>
        {row.map((name,index)=>{
          const only=window.icons && index===1
          const icon=window.icons?<svg width="1em" height="1em" viewBox="0 0 20 20" aria-hidden="true">
            <path fill="currentColor" d="M4 4H16V16H4Z"/>
          </svg>:undefined
          return <Tab key={name} value={name} icon={icon} aria-label={only?name:undefined}
            disabled={name==='Locked'}>{only?undefined:name}</Tab>
        })}
      </TabList>)}
    <span>History {history}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Tabs/>)
