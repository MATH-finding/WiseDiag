import { useEffect, useMemo, useState } from 'react'

import { useAuth } from '../auth/auth'
import {
  createUser,
  deleteUser,
  listRoles,
  listUsers,
  updateUser,
  updateUserPassword,
  type RoleRecord,
  type UserCreatePayload,
  type UserRecord,
  type UserUpdatePayload,
} from './api'

type UserFormState = {
  username: string
  email: string
  phone: string
  password: string
  displayName: string
  department: string
  title: string
  roleCodes: string[]
  isActive: boolean
}

type UserWorkspaceTab = 'create' | 'profile' | 'access' | 'password'

const emptyCreateForm: UserFormState = {
  username: '',
  email: '',
  phone: '',
  password: '',
  displayName: '',
  department: '',
  title: '',
  roleCodes: ['doctor'],
  isActive: true,
}

export function UsersPage() {
  const { can } = useAuth()
  const [users, setUsers] = useState<UserRecord[]>([])
  const [roles, setRoles] = useState<RoleRecord[]>([])
  const [selectedUserId, setSelectedUserId] = useState('')
  const [createForm, setCreateForm] = useState<UserFormState>(emptyCreateForm)
  const [editForm, setEditForm] = useState<UserFormState>(emptyCreateForm)
  const [workspaceTab, setWorkspaceTab] = useState<UserWorkspaceTab>('profile')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [passwordSaving, setPasswordSaving] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const selectedUser = useMemo(
    () => users.find((user) => user.id === selectedUserId) ?? users[0] ?? null,
    [users, selectedUserId],
  )

  useEffect(() => {
    let cancelled = false

    async function load() {
      try {
        setLoading(true)
        setError('')
        const [userRecords, roleRecords] = await Promise.all([listUsers(), listRoles()])
        if (!cancelled) {
          setUsers(userRecords)
          setRoles(roleRecords)
          setSelectedUserId(userRecords[0]?.id ?? '')
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : '无法加载用户管理数据。')
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    void load()

    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    if (!selectedUser) {
      setEditForm(emptyCreateForm)
      return
    }

    setEditForm({
      username: selectedUser.username,
      email: selectedUser.email,
      phone: selectedUser.phone,
      password: '',
      displayName: selectedUser.displayName,
      department: selectedUser.department,
      title: selectedUser.title,
      roleCodes: selectedUser.roleCodes,
      isActive: selectedUser.isActive,
    })
  }, [selectedUser])

  function updateCreateForm<K extends keyof UserFormState>(field: K, value: UserFormState[K]) {
    setCreateForm((current) => ({ ...current, [field]: value }))
    setError('')
    setSuccess('')
  }

  function updateEditForm<K extends keyof UserFormState>(field: K, value: UserFormState[K]) {
    setEditForm((current) => ({ ...current, [field]: value }))
    setError('')
    setSuccess('')
  }

  function toggleRole(field: 'create' | 'edit', roleCode: string) {
    const updater = field === 'create' ? updateCreateForm : updateEditForm
    const currentRoles = field === 'create' ? createForm.roleCodes : editForm.roleCodes
    const nextRoles = currentRoles.includes(roleCode)
      ? currentRoles.filter((code) => code !== roleCode)
      : [...currentRoles, roleCode]
    updater('roleCodes', nextRoles.length ? nextRoles : ['doctor'])
  }

  async function refreshUsers(nextSelectedUserId?: string) {
    const userRecords = await listUsers()
    setUsers(userRecords)
    setSelectedUserId((current) => {
      if (nextSelectedUserId && userRecords.some((user) => user.id === nextSelectedUserId)) {
        return nextSelectedUserId
      }
      if (current && userRecords.some((user) => user.id === current)) {
        return current
      }
      return userRecords[0]?.id ?? ''
    })
  }

  async function handleCreateUser(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (createForm.password.length < 6) {
      setError('密码长度不能少于 6 个字符。')
      return
    }
    try {
      setSaving(true)
      setError('')
      setSuccess('')
      const createdUser = await createUser(toCreatePayload(createForm))
      await refreshUsers(createdUser.id)
      setCreateForm(emptyCreateForm)
      setWorkspaceTab('profile')
      setSuccess('用户已创建。')
    } catch (err) {
      setError(err instanceof Error ? err.message : '创建用户失败。')
    } finally {
      setSaving(false)
    }
  }

  async function handleUpdateUser(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!selectedUser) {
      return
    }

    try {
      setSaving(true)
      setError('')
      setSuccess('')
      const updatedUser = await updateUser(selectedUser.id, toUpdatePayload(editForm))
      await refreshUsers(updatedUser.id)
      setSuccess('用户信息已更新。')
    } catch (err) {
      setError(err instanceof Error ? err.message : '更新用户失败。')
    } finally {
      setSaving(false)
    }
  }

  async function handleUpdatePassword(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!selectedUser || !editForm.password.trim()) {
      setError('请输入新密码后再提交。')
      return
    }
    if (editForm.password.length < 6) {
      setError('密码长度不能少于 6 个字符。')
      return
    }

    try {
      setPasswordSaving(true)
      setError('')
      setSuccess('')
      await updateUserPassword(selectedUser.id, { password: editForm.password })
      setEditForm((current) => ({ ...current, password: '' }))
      setSuccess('用户密码已更新。')
    } catch (err) {
      setError(err instanceof Error ? err.message : '更新密码失败。')
    } finally {
      setPasswordSaving(false)
    }
  }

  async function handleDeleteUser() {
    if (!selectedUser) {
      return
    }

    try {
      setDeleting(true)
      setError('')
      setSuccess('')
      await deleteUser(selectedUser.id)
      await refreshUsers()
      setWorkspaceTab('profile')
      setSuccess('用户已删除。')
    } catch (err) {
      setError(err instanceof Error ? err.message : '删除用户失败。')
    } finally {
      setDeleting(false)
    }
  }

  if (!can('users.manage')) {
    return (
      <section className="page-card page-card--status">
        <h2>无权访问用户管理</h2>
        <p className="page-card__description">当前账号无法查看或编辑平台用户。</p>
      </section>
    )
  }

  return (
    <div className="page-stack page-stack--compact">
      <section className="section-block intake-layout editorial-split">
        <div className="intake-main patients-main-column">
          <section className="page-card">
            <div className="workspace-header workspace-header--tight">
              <div>
                <h2>用户列表</h2>
                <p className="page-card__description">选择一个用户后，在右侧继续处理对应操作。</p>
              </div>
              <button type="button" className="primary-button" onClick={() => setWorkspaceTab('create')}>
                新建用户
              </button>
            </div>

            {loading ? <p className="page-card__description">用户列表加载中…</p> : null}
            {error ? <p className="status-error">{error}</p> : null}
            {success ? <p className="status-success">{success}</p> : null}

            {!loading && users.length === 0 ? (
              <div className="summary-note summary-note--soft">
                <p>当前还没有可展示的用户。</p>
              </div>
            ) : null}

            {!loading && users.length > 0 ? (
              <div className="patients-list">
                {users.map((user) => (
                  <button
                    key={user.id}
                    type="button"
                    className={user.id === selectedUser?.id ? 'patient-list-item patient-list-item--selected' : 'patient-list-item'}
                    onClick={() => {
                      setSelectedUserId(user.id)
                      setWorkspaceTab('profile')
                    }}
                  >
                    <strong>{user.displayName}</strong>
                    <span>{user.username}</span>
                    <small>
                      {(user.email || user.phone) ? [user.email, user.phone].filter(Boolean).join(' · ') : '未配置邮箱 / 手机号'}
                    </small>
                    <small>{user.roleCodes.join(' / ') || '无角色'} · {user.isActive ? '启用' : '停用'}</small>
                  </button>
                ))}
              </div>
            ) : null}
          </section>
        </div>

        <aside className="intake-sidepanel rag-sidepanel">
          <section className="page-card page-card--quiet">
            <div className="workspace-tabs">
              <button
                type="button"
                className={workspaceTab === 'profile' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                onClick={() => setWorkspaceTab('profile')}
              >
                基本资料
              </button>
              <button
                type="button"
                className={workspaceTab === 'access' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                onClick={() => setWorkspaceTab('access')}
              >
                权限与状态
              </button>
              <button
                type="button"
                className={workspaceTab === 'password' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                onClick={() => setWorkspaceTab('password')}
              >
                重置密码
              </button>
              <button
                type="button"
                className={workspaceTab === 'create' ? 'workspace-tab workspace-tab--active' : 'workspace-tab'}
                onClick={() => setWorkspaceTab('create')}
              >
                新建用户
              </button>
            </div>

            {workspaceTab === 'create' ? (
              <>
                <div className="workspace-header workspace-header--tight">
                  <div>
                    <h2>新建用户</h2>
                    <p className="page-card__description">填写账号信息后创建新用户。</p>
                  </div>
                </div>
                <form className="login-form" onSubmit={handleCreateUser}>
                  <UserFields form={createForm} roles={roles} onChange={updateCreateForm} onToggleRole={(roleCode) => toggleRole('create', roleCode)} mode="create" />
                  <button type="submit" className="primary-button" disabled={saving}>
                    {saving ? '创建中…' : '创建用户'}
                  </button>
                </form>
              </>
            ) : null}

            {workspaceTab !== 'create' && selectedUser ? (
              <>
                <div className="summary-list summary-list--inline summary-list--flat">
                  <div>
                    <span>用户</span>
                    <strong>{selectedUser.displayName}</strong>
                  </div>
                  <div>
                    <span>账号</span>
                    <strong>{selectedUser.username}</strong>
                  </div>
                  <div>
                    <span>邮箱</span>
                    <strong>{selectedUser.email || '未设置'}</strong>
                  </div>
                  <div>
                    <span>手机号</span>
                    <strong>{selectedUser.phone || '未设置'}</strong>
                  </div>
                  <div>
                    <span>状态</span>
                    <strong>{selectedUser.isActive ? '启用' : '停用'}</strong>
                  </div>
                </div>

                {workspaceTab === 'profile' ? (
                  <form className="login-form" onSubmit={handleUpdateUser}>
                    <div className="workspace-header workspace-header--tight">
                      <div>
                        <h2>基本资料</h2>
                        <p className="page-card__description">修改姓名、邮箱、手机号、科室和职称信息。</p>
                      </div>
                    </div>
                    <UserFields form={editForm} roles={roles} onChange={updateEditForm} onToggleRole={(roleCode) => toggleRole('edit', roleCode)} disableUsername mode="profile" />
                    <button type="submit" className="primary-button" disabled={saving}>
                      {saving ? '保存中…' : '保存资料'}
                    </button>
                  </form>
                ) : null}

                {workspaceTab === 'access' ? (
                  <form className="login-form" onSubmit={handleUpdateUser}>
                    <div className="workspace-header workspace-header--tight">
                      <div>
                        <h2>权限与状态</h2>
                        <p className="page-card__description">调整角色与账号启停用状态。</p>
                      </div>
                    </div>
                    <UserFields form={editForm} roles={roles} onChange={updateEditForm} onToggleRole={(roleCode) => toggleRole('edit', roleCode)} disableUsername mode="access" />
                    <div className="page-card__actions page-card__actions--inline">
                      <button type="submit" className="primary-button" disabled={saving}>
                        {saving ? '保存中…' : '保存设置'}
                      </button>
                      <button type="button" className="secondary-button" onClick={handleDeleteUser} disabled={deleting}>
                        {deleting ? '删除中…' : '删除用户'}
                      </button>
                    </div>
                  </form>
                ) : null}

                {workspaceTab === 'password' ? (
                  <form className="login-form" onSubmit={handleUpdatePassword}>
                    <div className="workspace-header workspace-header--tight">
                      <div>
                        <h2>重置密码</h2>
                        <p className="page-card__description">为当前用户设置新的登录密码。</p>
                      </div>
                    </div>
                    <label className="form-field form-field--full">
                      <span>新密码</span>
                      <input
                        type="password"
                        value={editForm.password}
                        onChange={(event) => updateEditForm('password', event.target.value)}
                        placeholder="请输入新的登录密码"
                        maxLength={128}
                      />
                    </label>
                    <button type="submit" className="primary-button" disabled={passwordSaving}>
                      {passwordSaving ? '更新中…' : '更新密码'}
                    </button>
                  </form>
                ) : null}
              </>
            ) : null}

            {workspaceTab !== 'create' && !selectedUser ? (
              <div className="summary-note summary-note--soft">
                <p>请先从左侧选择一个用户。</p>
              </div>
            ) : null}
          </section>
        </aside>
      </section>
    </div>
  )
}

function UserFields({
  form,
  roles,
  onChange,
  onToggleRole,
  disableUsername = false,
  mode = 'create',
}: {
  form: UserFormState
  roles: RoleRecord[]
  onChange: <K extends keyof UserFormState>(field: K, value: UserFormState[K]) => void
  onToggleRole: (roleCode: string) => void
  disableUsername?: boolean
  mode?: 'create' | 'profile' | 'access'
}) {
  return (
    <>
      {(mode === 'create' || mode === 'profile') && (
        <>
          <label className="form-field form-field--full">
            <span>用户名</span>
            <input
              type="text"
              value={form.username}
              onChange={(event) => onChange('username', event.target.value)}
              placeholder="例如：admin / doctor01"
              maxLength={64}
              disabled={disableUsername}
            />
          </label>

          {mode === 'create' ? (
            <label className="form-field form-field--full">
              <span>初始密码</span>
              <input
                type="password"
                value={form.password}
                onChange={(event) => onChange('password', event.target.value)}
                placeholder="请输入初始密码"
                maxLength={128}
              />
            </label>
          ) : null}

          <label className="form-field form-field--full">
            <span>姓名</span>
            <input type="text" value={form.displayName} onChange={(event) => onChange('displayName', event.target.value)} maxLength={80} />
          </label>

          <label className="form-field">
            <span>邮箱</span>
            <input
              type="email"
              value={form.email}
              onChange={(event) => onChange('email', event.target.value)}
              placeholder="请输入邮箱"
              autoComplete="email"
              maxLength={120}
            />
          </label>

          <label className="form-field">
            <span>手机号</span>
            <input
              type="tel"
              value={form.phone}
              onChange={(event) => onChange('phone', event.target.value)}
              placeholder="请输入手机号"
              autoComplete="tel"
              maxLength={32}
            />
          </label>

          <label className="form-field">
            <span>科室</span>
            <input type="text" value={form.department} onChange={(event) => onChange('department', event.target.value)} maxLength={80} />
          </label>

          <label className="form-field">
            <span>职称</span>
            <input type="text" value={form.title} onChange={(event) => onChange('title', event.target.value)} maxLength={80} />
          </label>
        </>
      )}

      {(mode === 'create' || mode === 'access') && (
        <>
          <div className="form-field form-field--full">
            <span>角色</span>
            <div className="page-card__actions page-card__actions--inline">
              {roles.map((role) => (
                <button
                  key={role.code}
                  type="button"
                  className={form.roleCodes.includes(role.code) ? 'primary-button' : 'secondary-button'}
                  onClick={() => onToggleRole(role.code)}
                >
                  {role.name}
                </button>
              ))}
            </div>
          </div>

          <label className="form-field form-field--full">
            <span>状态</span>
            <select value={form.isActive ? 'active' : 'inactive'} onChange={(event) => onChange('isActive', event.target.value === 'active')}>
              <option value="active">启用</option>
              <option value="inactive">停用</option>
            </select>
          </label>
        </>
      )}
    </>
  )
}

function toCreatePayload(form: UserFormState): UserCreatePayload {
  return {
    username: form.username,
    email: form.email,
    phone: form.phone,
    password: form.password,
    displayName: form.displayName,
    department: form.department,
    title: form.title,
    roleCodes: form.roleCodes,
    isActive: form.isActive,
  }
}

function toUpdatePayload(form: UserFormState): UserUpdatePayload {
  return {
    email: form.email,
    phone: form.phone,
    displayName: form.displayName,
    department: form.department,
    title: form.title,
    roleCodes: form.roleCodes,
    isActive: form.isActive,
  }
}
