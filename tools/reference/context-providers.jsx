import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  FluentProvider, webLightTheme, webDarkTheme, Button,
  SkeletonContextProvider, SkeletonItem, AvatarGroupProvider,
  AvatarGroupItem, BreadcrumbProvider, BreadcrumbButton
} from '@fluentui/react-components'

function Page(){
  const [small, toggle] = React.useReducer(v=>!v,false)
  const row={display:'flex',alignItems:'center',gap:12}
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:20,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16}}>
      <Button onClick={toggle}>Toggle size</Button>
      <div style={row} id="shapes">
        <SkeletonContextProvider value={{size:small?24:48,shape:'circle',animation:'pulse'}}>
          <SkeletonItem/>
          <SkeletonContextProvider value={{size:32,shape:'square'}}><SkeletonItem/></SkeletonContextProvider>
          <SkeletonItem size={40}/>
          <SkeletonItem/>
        </SkeletonContextProvider>
      </div>
      <div style={{display:'flex',alignItems:'center'}} id="people">
        <AvatarGroupProvider value={{size:small?24:40,layout:'spread',isOverflow:false}}>
          <AvatarGroupItem name="Ada Lovelace"/>
          <AvatarGroupItem name="Grace Hopper"/>
        </AvatarGroupProvider>
      </div>
      <div style={row} id="crumbs">
        <BreadcrumbProvider value={{size:small?'small':'large'}}>
          <BreadcrumbButton>Reports</BreadcrumbButton>
          <BreadcrumbProvider value={{size:'medium'}}><BreadcrumbButton>Quarter</BreadcrumbButton></BreadcrumbProvider>
          <BreadcrumbButton current>Summary</BreadcrumbButton>
        </BreadcrumbProvider>
      </div>
      <Button>After</Button>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
