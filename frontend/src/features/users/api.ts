import { API_BASE_URL } from '../../shared/config/api'
import { deleteJson, getJson, patchJson, postJson } from '../../shared/lib/http'

export type UserRecord = {
  id: string
  username: string
  email: string
  phone: string
  displayName: string
  department: string
  title: string
  isActive: boolean
  roleCodes: string[]
  createdAt: string
  updatedAt: string
  lastLoginAt: string
}

export type RoleRecord = {
  code: string
  name: string
  description: string
  permissionCodes: string[]
}

export type UserCreatePayload = {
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

export type UserUpdatePayload = {
  email: string
  phone: string
  displayName: string
  department: string
  title: string
  roleCodes: string[]
  isActive: boolean
}

export type UserPasswordUpdatePayload = {
  password: string
}

type ApiUserRecord = {
  id: string
  username: string
  email: string
  phone: string
  display_name: string
  department: string
  title: string
  is_active: boolean
  role_codes: string[]
  created_at: string
  updated_at: string
  last_login_at: string
}

type ApiRoleRecord = {
  code: string
  name: string
  description: string
  permission_codes: string[]
}

type ApiUserCreatePayload = {
  username: string
  email: string | null
  phone: string | null
  password: string
  display_name: string
  department: string
  title: string
  role_codes: string[]
  is_active: boolean
}

type ApiUserUpdatePayload = {
  email: string | null
  phone: string | null
  display_name: string
  department: string
  title: string
  role_codes: string[]
  is_active: boolean
}

type ApiUserPasswordUpdatePayload = {
  password: string
}

export async function listUsers(): Promise<UserRecord[]> {
  const response = await getJson<ApiUserRecord[]>(`${API_BASE_URL}/users`)
  return response.map(mapApiUserRecord)
}

export async function listRoles(): Promise<RoleRecord[]> {
  const response = await getJson<ApiRoleRecord[]>(`${API_BASE_URL}/users/roles`)
  return response.map(mapApiRoleRecord)
}

export async function createUser(payload: UserCreatePayload): Promise<UserRecord> {
  const response = await postJson<ApiUserRecord, ApiUserCreatePayload>(`${API_BASE_URL}/users`, toApiUserCreatePayload(payload))
  return mapApiUserRecord(response)
}

export async function updateUser(userId: string, payload: UserUpdatePayload): Promise<UserRecord> {
  const response = await patchJson<ApiUserRecord, ApiUserUpdatePayload>(`${API_BASE_URL}/users/${userId}`, toApiUserUpdatePayload(payload))
  return mapApiUserRecord(response)
}

export async function updateUserPassword(userId: string, payload: UserPasswordUpdatePayload): Promise<UserRecord> {
  const response = await patchJson<ApiUserRecord, ApiUserPasswordUpdatePayload>(`${API_BASE_URL}/users/${userId}/password`, {
    password: payload.password,
  })
  return mapApiUserRecord(response)
}

export async function deleteUser(userId: string): Promise<void> {
  await deleteJson(`${API_BASE_URL}/users/${userId}`)
}

function mapApiUserRecord(record: ApiUserRecord): UserRecord {
  return {
    id: record.id,
    username: record.username,
    email: record.email,
    phone: record.phone,
    displayName: record.display_name,
    department: record.department,
    title: record.title,
    isActive: record.is_active,
    roleCodes: record.role_codes,
    createdAt: record.created_at,
    updatedAt: record.updated_at,
    lastLoginAt: record.last_login_at,
  }
}

function mapApiRoleRecord(record: ApiRoleRecord): RoleRecord {
  return {
    code: record.code,
    name: record.name,
    description: record.description,
    permissionCodes: record.permission_codes,
  }
}

function toApiUserCreatePayload(payload: UserCreatePayload): ApiUserCreatePayload {
  return {
    username: payload.username.trim(),
    email: normalizeOptionalValue(payload.email, { lowercase: true }),
    phone: normalizeOptionalValue(payload.phone),
    password: payload.password,
    display_name: payload.displayName.trim(),
    department: payload.department.trim(),
    title: payload.title.trim(),
    role_codes: payload.roleCodes,
    is_active: payload.isActive,
  }
}

function toApiUserUpdatePayload(payload: UserUpdatePayload): ApiUserUpdatePayload {
  return {
    email: normalizeOptionalValue(payload.email, { lowercase: true }),
    phone: normalizeOptionalValue(payload.phone),
    display_name: payload.displayName.trim(),
    department: payload.department.trim(),
    title: payload.title.trim(),
    role_codes: payload.roleCodes,
    is_active: payload.isActive,
  }
}

function normalizeOptionalValue(value: string, options?: { lowercase?: boolean }): string | null {
  const trimmed = value.trim()
  if (!trimmed) {
    return null
  }

  return options?.lowercase ? trimmed.toLowerCase() : trimmed
}
