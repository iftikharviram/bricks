import { Component, type ReactNode } from 'react'

type Props = { children: ReactNode; fallback?: ReactNode }
type State = { hasError: boolean; error: Error | null }

export default class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, error: null }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error }
  }

  render() {
    if (this.state.hasError) {
      if (this.props.fallback) return this.props.fallback
      return (
        <div className="grid min-h-[400px] place-items-center p-8 text-center">
          <div>
            <div className="text-4xl">⚠️</div>
            <h2 className="mt-4 text-xl font-bold text-[#18251c]">Something went wrong</h2>
            <p className="mt-2 text-sm text-[#657168]">{this.state.error?.message || 'An unexpected error occurred'}</p>
            <button
              onClick={() => this.setState({ hasError: false, error: null })}
              className="mt-4 rounded-xl bg-[#26372b] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#1d2b21]"
            >
              Try again
            </button>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}
