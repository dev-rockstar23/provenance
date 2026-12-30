import { User, Shield, Clock } from 'lucide-react'
import { useCurrentUser } from '@/stores/authStore'
import { RoleBadge } from '@/components/shared/StatusBadge'
import { formatDateTime } from '@/lib/utils'

export default function UserProfile() {
  const user = useCurrentUser()

  return (
    <div className="p-6 max-w-2xl space-y-5">
      <div className="flex items-center gap-2">
        <User className="w-5 h-5 text-accent-cyan" />
        <h1 className="font-mono text-xl font-semibold text-text-primary tracking-widest">ACCOUNT PROFILE</h1>
      </div>

      <div className="panel p-6 space-y-4">
        <div className="flex items-center gap-4">
          <div className="w-14 h-14 rounded-full bg-accent-cyan/10 border-2 border-accent-cyan/30 flex items-center justify-center">
            <span className="font-mono text-xl font-bold text-accent-cyan">
              {user.username.slice(0, 2).toUpperCase()}
            </span>
          </div>
          <div>
            <h2 className="font-mono text-lg text-text-primary">{user.username}</h2>
            <div className="flex items-center gap-2 mt-1">
              <RoleBadge role={user.role} />
              <span className={`w-1.5 h-1.5 rounded-full ${user.is_active ? 'bg-verified' : 'bg-critical'}`} />
              <span className={`font-mono text-[10px] ${user.is_active ? 'text-verified' : 'text-critical'}`}>
                {user.is_active ? 'ACTIVE' : 'INACTIVE'}
              </span>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-4 pt-4 border-t border-border font-mono text-xs">
          <div>
            <p className="text-[10px] text-text-muted tracking-wider mb-0.5">EMAIL</p>
            <p className="text-text-primary">{user.email}</p>
          </div>
          {user.mobile_number && (
            <div>
              <p className="text-[10px] text-text-muted tracking-wider mb-0.5">MOBILE</p>
              <p className="text-text-primary">{user.mobile_number}</p>
            </div>
          )}
          <div>
            <p className="text-[10px] text-text-muted tracking-wider mb-0.5">ACCOUNT CREATED</p>
            <p className="text-text-muted">{formatDateTime(user.created_at)}</p>
          </div>
          {user.last_login_at && (
            <div>
              <p className="text-[10px] text-text-muted tracking-wider mb-0.5">LAST LOGIN</p>
              <p className="text-text-muted">{formatDateTime(user.last_login_at)}</p>
            </div>
          )}
          {user.last_login_ip && (
            <div>
              <p className="text-[10px] text-text-muted tracking-wider mb-0.5">LAST LOGIN IP</p>
              <p className="text-text-code">{user.last_login_ip}</p>
            </div>
          )}
        </div>
      </div>

      <div className="panel p-4 flex items-start gap-3">
        <Shield className="w-4 h-4 text-accent-cyan mt-0.5 flex-shrink-0" />
        <div className="font-mono text-xs text-text-muted space-y-1">
          <p className="text-text-primary">Security Notice</p>
          <p>Your account activity is monitored and logged. All access to digital evidence is recorded in the tamper-evident audit trail. Report any suspicious activity to your administrator immediately.</p>
        </div>
      </div>
    </div>
  )
}
