import { useState, useEffect } from 'react'
import axios from 'axios'
import ReactMarkdown from 'react-markdown'
import remarkMath from 'remark-math'
import rehypeKatex from 'rehype-katex'
import 'katex/dist/katex.min.css'

const API_BASE = 'http://127.0.0.1:8000'



const INK = '#101B33'      // near-navy ink, headings & the dark console
const PAPER = '#F3F5F8'    // cool workbook background (not warm cream)
const RULE = '#C8CDD8'     // hairline rule color
const GOLD = '#B9852E'     // signal accent (level badges, primary actions)
const TEAL = '#1F6F5C'     // correct / success
const BRICK = '#A83D3D'    // error / misconception flag
const SLATE = '#5B6472'    // secondary text

function App() {
  const [currentView, setCurrentView] = useState('dashboard')
  const [selectedTopic, setSelectedTopic] = useState(null)

  const [currentQuestion, setCurrentQuestion] = useState(null)
  const [currentDifficulty, setCurrentDifficulty] = useState(1)
  const [studentSteps, setStudentSteps] = useState('')
  const [confidence, setConfidence] = useState('Medium')


  const [sessionMemory, setSessionMemory] = useState([])

 
  const [profile, setProfile] = useState(null)

  const [isPageLoading, setIsPageLoading] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [agentLog, setAgentLog] = useState(null)
  const [activeIntervention, setActiveIntervention] = useState(null)
  const [isSuccess, setIsSuccess] = useState(false)

  // DASHBOARD MASTERY CARDS (fetched on load, one row per topic)
  const [allProfiles, setAllProfiles] = useState(null)

  // ADAPT-ON-ENTRY reasoning shown when a session starts
  const [startReasoning, setStartReasoning] = useState(null)

  // REFLECTION REPORT (end-of-session summary)
  const [reflection, setReflection] = useState(null)
  const [isReflectionLoading, setIsReflectionLoading] = useState(false)

  // EDUCATOR / TUITION-CENTRE VIEW (cohort-wide analytics)
  const [educatorStats, setEducatorStats] = useState(null)
  const [cohortInsight, setCohortInsight] = useState(null)
  const [isCohortLoading, setIsCohortLoading] = useState(false)

  const STUDENT_ID = 'student_01'

  const topics = [
    { id: 'algebra', title: 'Algebraic Equations', eyebrow: '01', desc: 'Linear, quadratic & simultaneous equations' },
    { id: 'fractions', title: 'Algebraic Fractions', eyebrow: '02', desc: 'Simplification and solving' },
    { id: 'geometry', title: 'Geometry & Theorems', eyebrow: '03', desc: 'Angles, triangles and circles' },
    { id: 'indices', title: 'Indices & Logarithms', eyebrow: '04', desc: 'Laws of indices and fractional powers' },
  ]

  useEffect(() => {
    fetchAllProfiles()
  }, [])

  const fetchAllProfiles = async () => {
    try {
      const res = await axios.get(`${API_BASE}/api/profile/all/${STUDENT_ID}`)
      setAllProfiles(res.data)
    } catch (error) {
      console.error('Failed to fetch profile summary:', error)
    }
  }

  
  const handleStartSession = async (topicId) => {
    setSelectedTopic(topicId)
    setCurrentView('tutor')
    setReflection(null)
    setIsPageLoading(true)
    try {
      const res = await axios.get(`${API_BASE}/api/session/start`, {
        params: { student_id: STUDENT_ID, topic: topicId },
      })
      setCurrentQuestion(res.data.question)
      setCurrentDifficulty(res.data.question.difficulty)
      setStartReasoning(res.data.reasoning)
      setStudentSteps('')
      setConfidence('Medium')
      setAgentLog(null)
      setActiveIntervention(null)
      setIsSuccess(false)
    } catch (error) {
      console.error('Failed to start session:', error)
    }
    setIsPageLoading(false)
    fetchProfile(topicId)
  }

  const handleEndSession = async () => {
    setIsReflectionLoading(true)
    try {
      const res = await axios.post(`${API_BASE}/api/session/reflection`, {
        student_id: STUDENT_ID,
        topic: selectedTopic,
        session_history: sessionMemory,
      })
      setReflection(res.data)
    } catch (error) {
      console.error('Failed to generate reflection report:', error)
    }
    setIsReflectionLoading(false)
  }

  const openEducatorView = async () => {
    setCurrentView('educator')
    setCohortInsight(null)
    try {
      const res = await axios.get(`${API_BASE}/api/educator/insights`)
      setEducatorStats(res.data)
    } catch (error) {
      console.error('Failed to fetch educator insights:', error)
    }
  }

  const handleGenerateCohortInsight = async () => {
    setIsCohortLoading(true)
    try {
      const res = await axios.post(`${API_BASE}/api/educator/cohort-insight`)
      setCohortInsight(res.data)
    } catch (error) {
      console.error('Failed to generate cohort insight:', error)
    }
    setIsCohortLoading(false)
  }

  const fetchProfile = async (topic) => {
    try {
      const res = await axios.get(`${API_BASE}/api/profile/${STUDENT_ID}/${topic}`)
      setProfile(res.data)
    } catch (error) {
      console.error('Failed to fetch profile:', error)
    }
  }

  
  const fetchNextQuestion = async (topic, targetDifficulty, excludeId) => {
    setIsPageLoading(true)
    try {
      const params = { difficulty: targetDifficulty, topic }
      if (excludeId) params.exclude_id = excludeId
      const res = await axios.get(`${API_BASE}/api/questions/next`, { params })
      setCurrentQuestion(res.data)
      setCurrentDifficulty(res.data.difficulty)

      setStudentSteps('')
      setConfidence('Medium')
      setAgentLog(null)
      setActiveIntervention(null)
      setIsSuccess(false)
    } catch (error) {
      console.error('Failed to fetch question:', error)
    }
    setIsPageLoading(false)
  }

  const handleTestAgent = async () => {
    if (!studentSteps.trim()) return alert('Please show your working out!')
    setIsLoading(true)
    setAgentLog(null)
    setActiveIntervention(null)
    setIsSuccess(false)

    try {
      const response = await axios.post(`${API_BASE}/api/agent/analyze`, {
        student_id: STUDENT_ID,
        topic: selectedTopic,
        question_text: currentQuestion.question_text,
        student_steps: studentSteps,
        confidence: confidence,
        session_history: sessionMemory,
      })

      setAgentLog(response.data)

      const newMemoryItem = {
        question: currentQuestion.question_text,
        user_steps: studentSteps,
        tool_called: response.data.tool_called,
        error_category: response.data.arguments?.error_category || 'None',
        timestamp: new Date().toLocaleTimeString(),
      }
      setSessionMemory((prev) => [...prev, newMemoryItem])

      if (response.data.tool_called === 'trigger_intervention' || response.data.tool_called === 'trigger_remedial_breakdown') {
        setActiveIntervention(response.data.arguments)
        fetchProfile(selectedTopic) // refresh persistent profile after a write
      } else if (response.data.tool_called === 'fetch_next_question') {
        setIsSuccess(true)
      }
    } catch (error) {
      console.error(error)
      setAgentLog({ error_message: 'API rate limit or connection error. Please wait a moment and try again.' })
    }
    setIsLoading(false)
  }

  // ---------------------------------------------------------------------
  // DASHBOARD
  // ---------------------------------------------------------------------
  if (currentView === 'dashboard') {
    return (
      <div className="min-h-screen" style={{ background: PAPER }}>
        <div className="max-w-5xl mx-auto px-6 pt-20 pb-24">
          <header className="mb-16">
            <p className="text-xs font-semibold tracking-[0.3em] uppercase mb-4" style={{ color: GOLD }}>
              O/Level Mathematics · Agentic Coach
            </p>
            <h1
              className="text-6xl mb-4 leading-[1.05]"
              style={{ fontFamily: "'Fraunces', Georgia, serif", color: INK, fontWeight: 600 }}
            >
              Mentora
            </h1>
            <p className="text-lg max-w-xl" style={{ color: SLATE }}>
              An AI coach that doesn't just mark your answer, it works out{' '}
              <em>why</em> you got there, and remembers next time.
            </p>
            <button
              onClick={openEducatorView}
              className="mt-6 text-xs font-semibold uppercase tracking-widest inline-flex items-center gap-1.5 hover:underline"
              style={{ color: SLATE }}
            >
              Educator / tuition-centre view →
            </button>
          </header>

          <div className="flex items-baseline justify-between mb-6 border-b pb-3" style={{ borderColor: RULE }}>
            <h2 className="text-sm font-semibold uppercase tracking-widest" style={{ color: INK }}>
              Choose a module
            </h2>
            <span className="text-xs" style={{ color: SLATE }}>{topics.length} available</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {topics.map((t) => {
              const p = allProfiles?.find((x) => x.topic === t.id)
              const attempted = p && p.attempt_count > 0
              const mastery = attempted ? Math.round((1 - p.error_count / p.attempt_count) * 100) : null
              const ringColor = mastery === null ? RULE : mastery >= 80 ? TEAL : mastery >= 50 ? GOLD : BRICK

              return (
                <button
                  key={t.id}
                  onClick={() => handleStartSession(t.id)}
                  className="relative text-left bg-white p-7 rounded-lg border transition-all hover:-translate-y-0.5 hover:shadow-lg group flex items-start gap-5"
                  style={{ borderColor: RULE, borderLeftWidth: '4px', borderLeftColor: GOLD }}
                >
                  <svg width="56" height="56" viewBox="0 0 56 56" className="shrink-0 mt-1">
                    <circle cx="28" cy="28" r="24" fill="none" stroke={RULE} strokeWidth="5" />
                    {mastery !== null && (
                      <circle
                        cx="28" cy="28" r="24" fill="none" stroke={ringColor} strokeWidth="5"
                        strokeDasharray={`${(mastery / 100) * 150.8} 150.8`}
                        strokeLinecap="round"
                        transform="rotate(-90 28 28)"
                      />
                    )}
                    <text x="28" y="32" textAnchor="middle" fontSize="13" fontWeight="600" fill={INK}
                      style={{ fontFamily: "'IBM Plex Mono', monospace" }}>
                      {mastery !== null ? `${mastery}%` : '—'}
                    </text>
                  </svg>

                  <div className="flex-1">
                    <span
                      className="block text-xs font-semibold tracking-widest mb-2"
                      style={{ color: GOLD, fontFamily: "'IBM Plex Mono', monospace" }}
                    >
                      {t.eyebrow}
                    </span>
                    <h3
                      className="text-xl mb-1"
                      style={{ fontFamily: "'Fraunces', Georgia, serif", color: INK, fontWeight: 600 }}
                    >
                      {t.title}
                    </h3>
                    <p className="text-sm mb-2" style={{ color: SLATE }}>{t.desc}</p>
                    <p className="text-xs" style={{ color: SLATE }}>
                      {attempted
                        ? `${p.attempt_count} attempt(s) · last issue: ${p.last_error_category || 'none'}`
                        : 'Not attempted yet'}
                    </p>
                  </div>

                  <span
                    className="absolute bottom-6 right-7 text-sm opacity-0 group-hover:opacity-100 transition-opacity"
                    style={{ color: GOLD }}
                  >
                    Start →
                  </span>
                </button>
              )
            })}
          </div>
        </div>
      </div>
    )
  }

  // ---------------------------------------------------------------------
  // EDUCATOR / TUITION-CENTRE VIEW
  // ---------------------------------------------------------------------
  if (currentView === 'educator') {
    const errorColor = (cat) =>
      cat === 'Arithmetic' ? GOLD : cat === 'Procedural' ? BRICK : cat === 'Conceptual' ? INK : SLATE

    return (
      <div className="min-h-screen" style={{ background: PAPER }}>
        <div className="max-w-4xl mx-auto px-6 pt-16 pb-24">
          <div className="flex justify-between items-start mb-10">
            <div>
              <p className="text-xs font-semibold tracking-[0.3em] uppercase mb-3" style={{ color: GOLD }}>
                Cohort analytics
              </p>
              <h1 className="text-4xl" style={{ fontFamily: "'Fraunces', Georgia, serif", color: INK, fontWeight: 600 }}>
                Educator view
              </h1>
            </div>
            <button
              onClick={() => setCurrentView('dashboard')}
              className="px-4 py-2 bg-white border rounded-md text-sm font-semibold hover:bg-gray-50 transition-colors"
              style={{ borderColor: RULE, color: INK }}
            >
              Back to dashboard
            </button>
          </div>

          {!educatorStats ? (
            <p className="text-sm" style={{ color: SLATE }}>Loading cohort statistics…</p>
          ) : (
            <>
              <div className="grid grid-cols-2 gap-5 mb-10">
                <div className="bg-white p-6 rounded-lg" style={{ border: `1px solid ${RULE}` }}>
                  <p className="text-xs font-semibold uppercase tracking-widest mb-2" style={{ color: SLATE }}>
                    Enrolled students
                  </p>
                  <p className="text-4xl" style={{ fontFamily: "'Fraunces', Georgia, serif", color: INK, fontWeight: 600 }}>
                    {educatorStats.total_students}
                  </p>
                </div>
                <div className="bg-white p-6 rounded-lg" style={{ border: `1px solid ${RULE}` }}>
                  <p className="text-xs font-semibold uppercase tracking-widest mb-2" style={{ color: SLATE }}>
                    Logged interactions
                  </p>
                  <p className="text-4xl" style={{ fontFamily: "'Fraunces', Georgia, serif", color: INK, fontWeight: 600 }}>
                    {educatorStats.total_interactions}
                  </p>
                </div>
              </div>

              <div className="mb-10">
                <h2 className="text-sm font-semibold uppercase tracking-widest mb-4 border-b pb-3" style={{ color: INK, borderColor: RULE }}>
                  Error category breakdown by topic
                </h2>
                {Object.keys(educatorStats.topic_breakdown).length === 0 ? (
                  <p className="text-sm" style={{ color: SLATE }}>No interactions logged yet — data appears here once students submit working.</p>
                ) : (
                  <div className="space-y-6">
                    {Object.entries(educatorStats.topic_breakdown).map(([topic, entries]) => {
                      const maxCount = Math.max(...entries.map((e) => e.count))
                      return (
                        <div key={topic} className="bg-white p-5 rounded-lg" style={{ border: `1px solid ${RULE}` }}>
                          <p className="text-sm font-semibold mb-3 capitalize" style={{ color: INK }}>{topic}</p>
                          <div className="space-y-2">
                            {entries.map((e) => (
                              <div key={e.error_category} className="flex items-center gap-3">
                                <span className="text-xs w-24 shrink-0" style={{ color: SLATE }}>{e.error_category}</span>
                                <div className="flex-1 h-3 rounded-full overflow-hidden" style={{ background: PAPER }}>
                                  <div
                                    className="h-full rounded-full"
                                    style={{ width: `${(e.count / maxCount) * 100}%`, background: errorColor(e.error_category) }}
                                  />
                                </div>
                                <span className="text-xs font-semibold w-6 text-right" style={{ color: INK }}>{e.count}</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )
                    })}
                  </div>
                )}
              </div>

              {educatorStats.top_misconceptions && educatorStats.top_misconceptions.length > 0 && (
                <div className="mb-10">
                  <h2 className="text-sm font-semibold uppercase tracking-widest mb-4 border-b pb-3" style={{ color: INK, borderColor: RULE }}>
                    Most common misconceptions
                  </h2>
                  <div className="bg-white rounded-lg p-5" style={{ border: `1px solid ${RULE}` }}>
                    <ol className="space-y-2 text-sm" style={{ color: INK }}>
                      {educatorStats.top_misconceptions.map((m, i) => (
                        <li key={i} className="flex justify-between gap-4">
                          <span>{i + 1}. {m.misconception}</span>
                          <span className="shrink-0 font-semibold" style={{ color: SLATE }}>×{m.freq}</span>
                        </li>
                      ))}
                    </ol>
                  </div>
                </div>
              )}

              <div>
                <h2 className="text-sm font-semibold uppercase tracking-widest mb-4 border-b pb-3" style={{ color: INK, borderColor: RULE }}>
                  AI cohort insight
                </h2>
                {!cohortInsight ? (
                  <button
                    onClick={handleGenerateCohortInsight}
                    disabled={isCohortLoading}
                    className="px-5 py-3 rounded-md text-sm font-semibold text-white disabled:opacity-50"
                    style={{ background: GOLD }}
                  >
                    {isCohortLoading ? 'Analysing cohort…' : 'Generate insight for this cohort'}
                  </button>
                ) : (
                  <div className="bg-white p-6 rounded-lg" style={{ border: `1px solid ${RULE}`, borderLeft: `4px solid ${GOLD}` }}>
                    <p className="text-xs font-semibold uppercase tracking-widest mb-2" style={{ color: GOLD }}>
                      Headline insight
                    </p>
                    <p className="text-sm mb-5" style={{ color: INK }}>{cohortInsight.headline_insight}</p>
                    <p className="text-xs font-semibold uppercase tracking-widest mb-2" style={{ color: TEAL }}>
                      Recommended group action
                    </p>
                    <p className="text-sm" style={{ color: INK }}>{cohortInsight.recommended_group_action}</p>
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    )
  }

  if (isPageLoading || !currentQuestion) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: PAPER }}>
        <p className="text-sm font-semibold tracking-widest uppercase" style={{ color: GOLD, fontFamily: "'IBM Plex Mono', monospace" }}>
          Loading Mentora engine…
        </p>
      </div>
    )
  }

  // ---------------------------------------------------------------------
  // TUTOR SESSION
  // ---------------------------------------------------------------------
  return (
    <div className="min-h-screen" style={{ background: PAPER }}>
      <div className="max-w-7xl mx-auto p-4 md:p-8">
        <header className="mb-6 flex justify-between items-center">
          <div>
            <p className="text-xs font-semibold tracking-[0.3em] uppercase" style={{ color: GOLD }}>Adaptive session</p>
            <h1 className="text-2xl" style={{ fontFamily: "'Fraunces', Georgia, serif", color: INK, fontWeight: 600 }}>
              Mentora
            </h1>
          </div>
          <div className="flex items-center gap-4">
            {profile && (
              <div className="hidden sm:block text-right text-xs" style={{ color: SLATE }}>
                <span className="font-semibold" style={{ color: INK }}>{profile.attempt_count}</span> logged attempt(s) ·{' '}
                <span className="font-semibold" style={{ color: profile.error_count > 0 ? BRICK : TEAL }}>
                  {profile.error_count}
                </span>{' '}
                error(s) on record
              </div>
            )}
            <button
              onClick={handleEndSession}
              disabled={isReflectionLoading || sessionMemory.length === 0}
              className="px-4 py-2 rounded-md text-sm font-semibold text-white disabled:opacity-40 transition-colors"
              style={{ background: INK }}
            >
              {isReflectionLoading ? 'Generating report…' : 'End session & reflect'}
            </button>
            <button
              onClick={() => { setCurrentView('dashboard'); fetchAllProfiles() }}
              className="px-4 py-2 bg-white border rounded-md text-sm font-semibold hover:bg-gray-50 transition-colors"
              style={{ borderColor: RULE, color: INK }}
            >
              Exit to dashboard
            </button>
          </div>
        </header>

        {startReasoning && (
          <div
            className="mb-6 px-4 py-3 rounded-md text-sm flex items-start gap-2"
            style={{ background: '#FBF3E7', border: `1px solid ${GOLD}`, color: INK }}
          >
            <span className="font-semibold shrink-0" style={{ color: GOLD }}>Adaptive start:</span>
            <span>{startReasoning}</span>
          </div>
        )}

        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          {/* LEFT COLUMN: Workbook */}
          <div
            className="bg-white p-7 rounded-lg shadow-sm flex flex-col justify-between min-h-[600px] relative"
            style={{ borderLeft: `4px solid ${BRICK}`, border: `1px solid ${RULE}`, borderLeftWidth: '4px', borderLeftColor: BRICK }}
          >
            {isSuccess ? (
              <div className="flex flex-col h-full items-center justify-center text-center">
                <p className="text-xs font-semibold tracking-widest uppercase mb-3" style={{ color: TEAL }}>Verified correct</p>
                <h3 className="text-3xl mb-3" style={{ fontFamily: "'Fraunces', Georgia, serif", color: INK, fontWeight: 600 }}>
                  Flawless logic.
                </h3>
                <p className="mb-8 text-base max-w-sm" style={{ color: SLATE }}>
                  The agent line-checked every step and found no errors in your methodology.
                </p>
                <button
                  onClick={() => fetchNextQuestion(selectedTopic, Math.min(currentDifficulty + 1, 3), currentQuestion.id)}
                  className="w-full text-white py-4 rounded-md font-semibold transition-colors mt-auto text-base"
                  style={{ background: TEAL }}
                >
                  Level up & load next question
                </button>
              </div>
            ) : activeIntervention ? (
              <div className="flex flex-col h-full">
                <div>
                  <p className="text-xs font-semibold tracking-widest uppercase mb-6" style={{ color: BRICK }}>
                    Targeted intervention
                  </p>

                  <div className="border-l-2 pl-5 mb-6" style={{ borderColor: BRICK }}>
                    <div className="flex justify-between items-center mb-2">
                      <h4 className="font-semibold" style={{ color: INK }}>Logic flaw identified</h4>
                      <span
                        className="text-xs font-semibold px-2 py-1 rounded uppercase tracking-wide"
                        style={{ background: '#F5E9E9', color: BRICK }}
                      >
                        {activeIntervention.error_category || 'Procedural'}
                      </span>
                    </div>
                    <p className="text-sm" style={{ color: SLATE }}>{activeIntervention.identified_misconception}</p>
                  </div>

                  <div className="prose prose-sm max-w-none mb-6 p-6 rounded-md" style={{ background: PAPER, color: INK }}>
                    <ReactMarkdown remarkPlugins={[remarkMath]} rehypePlugins={[rehypeKatex]}>
                      {activeIntervention.custom_explanation}
                    </ReactMarkdown>
                  </div>

                  {activeIntervention.recommended_action_plan && (
                    <div className="p-4 rounded-md mb-6" style={{ background: '#FBF3E7', border: `1px solid ${GOLD}` }}>
                      <h5 className="font-semibold text-sm mb-1" style={{ color: GOLD }}>Multi-step action plan</h5>
                      <p className="text-sm" style={{ color: INK }}>{activeIntervention.recommended_action_plan}</p>
                    </div>
                  )}

                  {activeIntervention.psychological_note && (
                    <p className="text-xs italic mb-6" style={{ color: SLATE }}>{activeIntervention.psychological_note}</p>
                  )}
                </div>

                <button
                  onClick={() => fetchNextQuestion(selectedTopic, Math.max(currentDifficulty - 1, 1), currentQuestion.id)}
                  className="w-full text-white py-4 rounded-md font-semibold transition-colors mt-auto text-base"
                  style={{ background: INK }}
                >
                  Practise an easier one
                </button>
              </div>
            ) : (
              <>
                <div>
                  <div className="mb-6 flex items-center gap-3">
                    <span
                      className="text-xs font-semibold px-3 py-1 rounded-full uppercase tracking-wide"
                      style={{ background: PAPER, color: INK, border: `1px solid ${RULE}` }}
                    >
                      {selectedTopic}
                    </span>
                    <span
                      className="text-xs font-semibold px-3 py-1 rounded-full uppercase tracking-wide"
                      style={{
                        background: currentDifficulty === 1 ? '#EAF3EF' : currentDifficulty === 2 ? '#FBF3E7' : '#F5E9E9',
                        color: currentDifficulty === 1 ? TEAL : currentDifficulty === 2 ? GOLD : BRICK,
                      }}
                    >
                      Level {currentDifficulty}
                    </span>
                  </div>

                  <div className="text-2xl mb-8 prose max-w-none" style={{ fontFamily: "'Fraunces', Georgia, serif", color: INK }}>
                    <ReactMarkdown remarkPlugins={[remarkMath]} rehypePlugins={[rehypeKatex]}>
                      {currentQuestion.question_text}
                    </ReactMarkdown>
                  </div>

                  <div className="mb-8">
                    <label className="block text-xs font-semibold mb-3 uppercase tracking-widest" style={{ color: SLATE }}>
                      Your working out
                    </label>
                    <textarea
                      value={studentSteps}
                      onChange={(e) => setStudentSteps(e.target.value)}
                      placeholder="Type your step-by-step logic here..."
                      className="w-full p-4 rounded-md h-48 text-base transition-all resize-none focus:outline-none focus:ring-2"
                      style={{
                        border: `1px solid ${RULE}`,
                        fontFamily: "'IBM Plex Mono', monospace",
                        color: INK,
                        boxShadow: 'none',
                      }}
                    />
                    <div className="flex items-center gap-3 mt-4">
                      <label className="text-xs font-semibold uppercase tracking-widest" style={{ color: SLATE }}>
                        Confidence
                      </label>
                      <select
                        value={confidence}
                        onChange={(e) => setConfidence(e.target.value)}
                        className="text-sm px-3 py-1.5 rounded-md"
                        style={{ border: `1px solid ${RULE}`, color: INK }}
                      >
                        <option>Low</option>
                        <option>Medium</option>
                        <option>High</option>
                      </select>
                    </div>
                  </div>
                </div>

                <button
                  onClick={handleTestAgent}
                  disabled={isLoading}
                  className="w-full text-white py-4 rounded-md font-semibold disabled:opacity-50 transition-all mt-auto text-base"
                  style={{ background: GOLD }}
                >
                  {isLoading ? 'Agent is reviewing your working…' : 'Submit for AI review'}
                </button>
              </>
            )}
          </div>

          {/* RIGHT COLUMN: Agent Console */}
          <div
            className="rounded-lg shadow-xl p-6 overflow-hidden flex flex-col max-h-[800px]"
            style={{ background: INK, fontFamily: "'IBM Plex Mono', monospace" }}
          >
            <div className="flex justify-between items-center border-b pb-4 mb-4" style={{ borderColor: '#243050' }}>
              <h3 className="uppercase tracking-widest text-xs font-semibold" style={{ color: '#8B95AC', fontFamily: "'Inter', sans-serif" }}>
                Agent orchestrator log
              </h3>
              <span className="flex h-2.5 w-2.5">
                <span
                  className="relative inline-flex rounded-full h-2.5 w-2.5"
                  style={{ background: isLoading ? GOLD : TEAL }}
                ></span>
              </span>
            </div>

            <div className="flex-1 overflow-y-auto pr-2 text-sm" style={{ color: '#9FE3C4' }}>
              {/* SESSION MEMORY VISUALIZER */}
              <div className="p-3 rounded-md mb-4" style={{ background: '#0B1428', border: '1px solid #243050' }}>
                <p className="text-xs font-semibold uppercase mb-2" style={{ color: '#8B95AC' }}>
                  Session buffer ({sessionMemory.length} record{sessionMemory.length === 1 ? '' : 's'})
                </p>
                {sessionMemory.length === 0 ? (
                  <p className="text-xs italic" style={{ color: '#4B5670' }}>Empty. Submit a question to populate.</p>
                ) : (
                  <div className="space-y-1">
                    {sessionMemory.map((item, idx) => (
                      <div
                        key={idx}
                        className="text-xs flex justify-between pb-1"
                        style={{ color: '#8B95AC', borderBottom: '1px solid #1B2540' }}
                      >
                        <span>[{item.timestamp}] {item.tool_called}</span>
                        <span style={{ color: item.error_category !== 'None' ? '#E0A94A' : '#9FE3C4' }}>
                          {item.error_category}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {profile && (
                <div className="p-3 rounded-md mb-4" style={{ background: '#0B1428', border: '1px solid #243050' }}>
                  <p className="text-xs font-semibold uppercase mb-2" style={{ color: '#8B95AC' }}>
                    Persistent profile — {selectedTopic}
                  </p>
                  <p className="text-xs" style={{ color: '#8B95AC' }}>
                    {profile.attempt_count} attempt(s) logged · dominant issue: {profile.last_error_category || 'none yet'}
                    {profile.next_scheduled_review && (
                      <> · review scheduled for {new Date(profile.next_scheduled_review).toLocaleDateString()}</>
                    )}
                  </p>
                </div>
              )}

              {!agentLog && !isLoading && (
                <p className="italic" style={{ color: '#4B5670' }}>Listening for student payload…</p>
              )}

              {isLoading && (
                <div className="space-y-2" style={{ color: '#E0A94A' }}>
                  <p>→ POST /api/agent/analyze</p>
                  <p>→ Diagnosing step-by-step logic…</p>
                  <p>→ Calling update_student_profile()…</p>
                  <p>→ Reconciling with persistent memory…</p>
                </div>
              )}

              {agentLog && (
                <div className="space-y-5">
                  {agentLog.error_message && (
                    <div className="p-4 rounded-md" style={{ background: '#3A1414', border: `1px solid ${BRICK}`, color: '#F0C9C9' }}>
                      <p className="font-semibold mb-1" style={{ color: '#fff' }}>System notice</p>
                      <p className="text-xs break-words">{agentLog.error_message}</p>
                    </div>
                  )}

                  {agentLog.session_memory_insight && (
                    <div className="p-3 rounded-md" style={{ background: '#0F1F3A', border: '1px solid #243050' }}>
                      <p className="font-semibold text-xs uppercase mb-1" style={{ color: '#8FA6D6' }}>Memory synthesis</p>
                      <p className="text-xs" style={{ color: '#C4D0EE' }}>{agentLog.session_memory_insight}</p>
                    </div>
                  )}

                  {agentLog.agent_thought_process && (
                    <div className="p-4 rounded-md" style={{ background: '#0B1428' }}>
                      <p className="font-semibold mb-2 text-xs uppercase tracking-wider" style={{ color: '#8B95AC' }}>
                        Internal monologue
                      </p>
                      <p className="leading-relaxed" style={{ color: '#9FA9C4' }}>{agentLog.agent_thought_process}</p>
                    </div>
                  )}

                  {agentLog.agent_trace && agentLog.agent_trace.length > 0 && (
                    <div className="p-4 rounded-md" style={{ background: '#0B1428', border: '1px solid #243050' }}>
                      <p className="font-semibold mb-2 text-xs uppercase tracking-wider" style={{ color: '#8B95AC' }}>
                        Tool call sequence
                      </p>
                      <ol className="space-y-1 text-xs" style={{ color: '#9FE3C4' }}>
                        {agentLog.agent_trace.map((t, i) => (
                          <li key={i}>{i + 1}. {t.tool}()</li>
                        ))}
                      </ol>
                    </div>
                  )}

                  {agentLog.tool_called && (
                    <div className="p-5 rounded-md" style={{ background: '#0F1F3A', border: '1px solid #2E3F6B' }}>
                      <p className="font-semibold mb-3 flex items-center gap-2" style={{ color: '#8FA6D6' }}>
                        <span
                          className="text-white px-2 py-0.5 rounded text-xs"
                          style={{ background: '#2E3F6B', fontFamily: "'Inter', sans-serif" }}
                        >
                          Final decision
                        </span>
                        {agentLog.tool_called}()
                      </p>

                      {agentLog.arguments && (
                        <div className="mt-3 p-3 rounded-md" style={{ background: '#0B1428', border: '1px solid #1B2540' }}>
                          <p className="text-xs mb-2" style={{ color: '#4B5670' }}>Payload</p>
                          <pre className="text-xs overflow-x-auto whitespace-pre-wrap" style={{ color: '#9FE3C4' }}>
                            {JSON.stringify(agentLog.arguments, null, 2)}
                          </pre>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {reflection && (
        <div
          className="fixed inset-0 flex items-center justify-center p-4 z-50"
          style={{ background: 'rgba(16, 27, 51, 0.55)' }}
          onClick={() => setReflection(null)}
        >
          <div
            className="bg-white rounded-lg max-w-lg w-full p-8 relative"
            style={{ borderTop: `4px solid ${GOLD}` }}
            onClick={(e) => e.stopPropagation()}
          >
            <p className="text-xs font-semibold tracking-widest uppercase mb-3" style={{ color: GOLD }}>
              Reflection report — {selectedTopic}
            </p>
            <h3 className="text-2xl mb-4" style={{ fontFamily: "'Fraunces', Georgia, serif", color: INK, fontWeight: 600 }}>
              Session summary
            </h3>

            <p className="text-sm mb-5" style={{ color: SLATE }}>{reflection.session_summary}</p>

            {reflection.misconceptions_addressed && reflection.misconceptions_addressed.length > 0 && (
              <div className="mb-5">
                <p className="text-xs font-semibold uppercase tracking-widest mb-2" style={{ color: INK }}>
                  Misconceptions addressed
                </p>
                <ul className="text-sm space-y-1 list-disc list-inside" style={{ color: SLATE }}>
                  {reflection.misconceptions_addressed.map((m, i) => <li key={i}>{m}</li>)}
                </ul>
              </div>
            )}

            {reflection.improvement_trend && (
              <div className="mb-5 p-3 rounded-md" style={{ background: PAPER }}>
                <p className="text-xs font-semibold uppercase tracking-widest mb-1" style={{ color: TEAL }}>
                  Improvement trend
                </p>
                <p className="text-sm" style={{ color: INK }}>{reflection.improvement_trend}</p>
              </div>
            )}

            {reflection.recommended_next_steps && (
              <div className="mb-6 p-3 rounded-md" style={{ background: '#FBF3E7', border: `1px solid ${GOLD}` }}>
                <p className="text-xs font-semibold uppercase tracking-widest mb-1" style={{ color: GOLD }}>
                  Recommended next steps
                </p>
                <p className="text-sm" style={{ color: INK }}>{reflection.recommended_next_steps}</p>
              </div>
            )}

            <button
              onClick={() => setReflection(null)}
              className="w-full py-3 rounded-md font-semibold text-white text-sm"
              style={{ background: INK }}
            >
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

export default App

