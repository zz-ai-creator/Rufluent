import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Skeleton,SkeletonItem,webDarkTheme,webLightTheme} from '@fluentui/react-components'

createRoot(document.body).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',height:320,padding:16,boxSizing:'border-box',gap:12}}>
      <SkeletonItem/>
      <Skeleton aria-label="Profile" shape="circle" size={40}>
        <SkeletonItem/>
        <SkeletonItem shape="square" size={32}/>
      </Skeleton>
      <Skeleton aria-label="Details" animation="pulse" size={24}>
        <SkeletonItem/>
        <SkeletonItem shape="circle"/>
      </Skeleton>
      <Skeleton aria-label="Preview" appearance="translucent" shape="square" size={48}>
        <SkeletonItem/>
        <Skeleton aria-label="Nested">
          <SkeletonItem/>
        </Skeleton>
        <SkeletonItem animation="pulse" shape="rectangle" size={28}/>
      </Skeleton>
  </FluentProvider>
)
