import React from 'react'
import {createRoot} from 'react-dom/client'
import {flushSync} from 'react-dom'
import {FluentProvider,InlineDrawer,DrawerHeader,DrawerHeaderNavigation,DrawerHeaderTitle,
  DrawerBody,DrawerFooter,Button,webLightTheme,webDarkTheme} from '@fluentui/react-components'

function Sample({position,size,separator,plain,rtl}){
  const [open,show]=React.useState(true)
  const [count,save]=React.useState(0)
  const bottom=position==='bottom'
  const end=bottom||position==='end'
  const work=<div style={{flex:1,display:'flex',alignItems:'flex-start',padding:24}}>
    <Button onClick={()=>show(true)}>Open</Button>
  </div>
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'}
    style={{height:'100vh',display:'flex',flexDirection:bottom?'column':'row',background:window.dark?'#141414':'#f5f5f5'}}>
    {end&&work}
    <InlineDrawer open={open} position={position} size={size} separator={separator}>
      {!plain&&<DrawerHeader>
        <DrawerHeaderNavigation aria-label="History">
          <Button appearance="subtle" onClick={()=>save(0)}>Reset</Button>
        </DrawerHeaderNavigation>
        <DrawerHeaderTitle action={<Button appearance="subtle" onClick={()=>show(false)}>Close</Button>}>
          Report
        </DrawerHeaderTitle>
      </DrawerHeader>}
      <DrawerBody><div>Saved {count}</div></DrawerBody>
      {!plain&&<DrawerFooter>
        <Button appearance="primary" onClick={()=>save(n=>n+1)}>Save</Button>
        <Button onClick={()=>show(false)}>Cancel</Button>
      </DrawerFooter>}
    </InlineDrawer>
    {!end&&work}
  </FluentProvider>
}
const root=createRoot(document.getElementById('app'))
window.sample=(id,props)=>flushSync(()=>root.render(<Sample key={id} {...props}/>))
