import React from 'react'
import {createRoot} from 'react-dom/client'
import {PresenceBadge,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
const sizes=['medium']
const statuses=['available','away','blocked','busy','do-not-disturb','offline','out-of-office','unknown']
const rows=window.rows=[false,true].flatMap(outOfOffice=>statuses.flatMap(status=>
  sizes.map(size=>({status,outOfOffice,size}))))
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}>
    <div style={{background:window.scheme==='dark'?'#424242':'#e0e0e0',display:'grid',gridTemplateColumns:'repeat(8,48px)'}}>
      {rows.map((props,index)=><div key={index} style={{height:48,display:'grid',placeItems:'center'}}><PresenceBadge {...props} icon={<svg viewBox="0 0 20 20" width="16" height="16"><path fill="currentColor" d="M0 0H20V20H0Z"/></svg>}/></div>)}
    </div>
  </FluentProvider>
)
