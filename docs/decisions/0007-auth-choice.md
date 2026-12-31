# 0007 — Auth choice: JWT + argon2

## Question
How should Stage 2 login work (token format, password hashing)?

## Options tried
- Token: sessions (server-side) vs JWT (stateless)
- JWT library: pyjwt vs python-jose
- Password hashing: passlib[bcrypt] vs argon2-cffi

## Result
Stage 2 is a JSON API ("through an API with login", handbook Page 1);
stateless bearer tokens fit better than server sessions. pyjwt is small,
maintained, pure-Python. argon2-cffi is the current OWASP recommendation
and has no bcrypt 72-byte limit. passlib is unmaintained since 2020.

## Choice
- pyjwt (HS256) bearer tokens; secret from settings (SECRET_KEY), never hardcoded
- argon2-cffi PasswordHasher for password hashing
- Token contains sub (user email), iat, exp; default expiry 60 minutes
- Login is JSON POST /auth/login (email + password), not OAuth2 form
- get_current_user dependency reads Authorization: Bearer, decodes, loads user
- check_permission(user, contract) exists per handbook Page 4 ("check permission
  twice"); Stage 2 rule: allowed roles {admin, analyst, reviewer}

## When to look again
- When contract-level ACL (owner/department) is needed: extend check_permission
- If a web UI needs Swagger's Authorize button: switch to OAuth2PasswordBearer
- If refresh tokens / longer sessions are needed: add refresh token flow
