import React from 'react'
import {createRoot} from 'react-dom/client'
import {Tree,TreeItem,TreeItemLayout,TreeRootReset,Button,FluentProvider,webDarkTheme,webLightTheme} from '@fluentui/react-components'
function Reset(){
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{height:'100vh',display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16,padding:20,boxSizing:'border-box'}}>
    <Button>Before</Button>
    <Tree aria-label="Library" size="small" style={{width:300}} defaultOpenItems={['S']}>
      <TreeItem itemType="branch" value="S">
        <TreeItemLayout>Shared</TreeItemLayout>
        <TreeRootReset>
          <Tree aria-label="Local">
            <TreeItem itemType="branch" value={window.shared ? "S" : "P"}>
              <TreeItemLayout>Private</TreeItemLayout>
              <Tree>
                <TreeItem itemType="leaf" value="N"><TreeItemLayout>Notes</TreeItemLayout></TreeItem>
              </Tree>
            </TreeItem>
            <TreeItem itemType="leaf" value="D"><TreeItemLayout>Downloads</TreeItemLayout></TreeItem>
          </Tree>
        </TreeRootReset>
      </TreeItem>
      <TreeItem itemType="leaf" value="R"><TreeItemLayout>Recent</TreeItemLayout></TreeItem>
    </Tree>
    <Button>After</Button>
  </FluentProvider>
}
createRoot(document.querySelector('#app')).render(<Reset/>)
