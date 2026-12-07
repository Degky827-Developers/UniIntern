import { http, HttpResponse } from 'msw';
import type { LoginResponse, User } from '@/types';

const MOCK_USER: User = {
  id: 'usr_mock_01',
  email: 'student@uniintern.edu',
  fullName: 'Amina Hassan',
  role: 'student',
};

export const handlers = [
  http.post('*/auth/login', () => {
    const payload: LoginResponse = {
      user: MOCK_USER,
      accessToken: 'mock-access-token',
    };
    return HttpResponse.json(payload, { status: 200 });
  }),

  http.get('*/auth/me', ({ request }) => {
    const authHeader = request.headers.get('Authorization');
    if (!authHeader || !authHeader.startsWith('Bearer ')) {
      return HttpResponse.json({ detail: 'Not authenticated' }, { status: 401 });
    }
    return HttpResponse.json(MOCK_USER, { status: 200 });
  }),

  http.get('*/auth/force-401', () => {
    return HttpResponse.json({ detail: 'Session expired' }, { status: 401 });
  }),
];
