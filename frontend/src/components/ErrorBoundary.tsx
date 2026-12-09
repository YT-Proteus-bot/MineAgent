import { Component, type ErrorInfo, type ReactNode } from 'react'

type Props = { children: ReactNode }
type State = { error: Error | null; stack: string; copied: boolean }

/**
 * 兜住渲染期异常。
 *
 * 没有这层的时候，任何一个组件抛错都会让 React 把整棵树卸载掉，
 * 页面剩下一个空的 #root（背景是深色，看起来就是「突然黑屏」），
 * 而且没有任何线索。这里改成显示错误详情 + 重载，至少知道发生了什么。
 */
export default class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null, stack: '', copied: false }

  static getDerivedStateFromError(error: Error): Partial<State> {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    // 控制台留一份完整栈，方便复制给开发者
    console.error('[MineAgent] 界面渲染出错：', error, info.componentStack)
    this.setState({ stack: `${error.stack || error.message}\n\n组件栈：\n${info.componentStack || ''}` })
  }

  private copy = async () => {
    try {
      await navigator.clipboard.writeText(this.state.stack)
      this.setState({ copied: true })
    } catch {
      this.setState({ copied: false })
    }
  }

  render() {
    const { error, stack, copied } = this.state
    if (!error) return this.props.children

    return (
      <div className="crash-screen">
        <div className="crash-card">
          <div className="crash-title">界面出错了</div>
          <div className="crash-desc">
            这是界面在渲染时抛的异常，不是你的操作有问题。
            <br />
            画布上已保存的内容不受影响；刷新后会回到上次保存的状态。
          </div>
          <div className="crash-actions">
            <button className="primary" onClick={() => window.location.reload()}>
              重新加载
            </button>
            <button onClick={this.copy}>{copied ? '已复制' : '复制错误信息'}</button>
            <button onClick={() => this.setState({ error: null, stack: '', copied: false })}>
              重试渲染
            </button>
          </div>
          <details className="crash-detail">
            <summary>错误详情</summary>
            <pre>{stack || String(error)}</pre>
          </details>
        </div>
      </div>
    )
  }
}
