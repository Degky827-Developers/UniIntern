import { http, HttpResponse } from 'msw';
import type { LoginResponse, User } from '@/types';

const MOCK_USER: User = {
  id: 'usr_mock_01',
  email: 'student@uniintern.edu',
  full_name: 'Amina Hassan',
  role: 'student',
};

export const handlers = [
  http.post('*/auth/login', () => {
    const payload: LoginResponse = {
      user: MOCK_USER,
      access_token: 'mock-access-token',
    };
    return HttpResponse.json(payload, { status: 200 });
  }),

  http.get('*/auth/me', ({ request }) => {
    const authHeader = request.headers.get('Authorization');
    if (!authHeader || !authHeader.startsWith('Bearer ')) {
      return HttpResponse.json(
        { error: { code: 401, message: 'Not authenticated' } },
        { status: 401 },
      );
    }
    return HttpResponse.json(MOCK_USER, { status: 200 });
  }),

  http.get('*/auth/force-401', () => {
    return HttpResponse.json({ error: { code: 401, message: 'Session expired' } }, { status: 401 });
  }),
];
