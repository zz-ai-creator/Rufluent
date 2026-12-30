import React from 'react'
import {createRoot} from 'react-dom/client'
import {AvatarGroup,AvatarGroupItem,AvatarGroupPopover,Button,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.rows=[[16,2],[20,3],[24,4],[28,9],[32,12],[36,99],[40,100],[48,5],[56,3],[72,101],[96,6],[120,8]]
function Page(){
  const [index,next]=React.useReducer(i=>(i+1)%window.rows.length,0)
  const [size,count]=window.rows[index]
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:24,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:24}}>
      <Button onClick={next}>Next</Button>
      <AvatarGroup aria-label="Readers" size={size} layout={index%2?'spread':'stack'}>
        <AvatarGroupItem name="Ada Lovelace"/>
        <AvatarGroupPopover count={count}><AvatarGroupItem name="Grace Hopper"/></AvatarGroupPopover>
      </AvatarGroup>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
