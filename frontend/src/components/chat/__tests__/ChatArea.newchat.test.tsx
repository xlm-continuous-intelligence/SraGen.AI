/**
 * Regression test for the "new chat" bug fixed in commit d24a806.
 *
 * BUG: When navigating to a new chat (id="new") with an organization set in
 * localStorage, the initial organization message was only injected inside the
 * `convertMessagesWithFiles` effect whose deps were [content, files, setMessages, id].
 * If a user navigated away from a chat and back to "new" without those deps
 * changing in a way that re-triggered the effect, the initial message never
 * appeared — leaving the user with a blank chat.
 *
 * FIX: A dedicated useEffect watching [id, messages.length] was added so that
 * `setInitialOrganizationMessage()` is called every time the route becomes
 * id="new", regardless of whether `content` or `files` changed.
 */

import { render, act } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import ChatArea from '../ChatArea';

/* ------------------------------------------------------------------ */
/*  jsdom polyfills                                                   */
/* ------------------------------------------------------------------ */

// scrollIntoView is not implemented in jsdom
Element.prototype.scrollIntoView = jest.fn();

/* ------------------------------------------------------------------ */
/*  Mocks                                                             */
/* ------------------------------------------------------------------ */

// Track calls to setMessages so we can assert the initial message was injected
const mockSetMessages = jest.fn();
const mockAddMessage = jest.fn();

jest.mock('@/contexts/ChatHistoryContext', () => ({
  useChatHistory: () => ({
    messages: [],
    addMessage: mockAddMessage,
    setMessages: mockSetMessages,
    chats: [],
  }),
}));

jest.mock('@/contexts/SettingsContext', () => ({
  useSettings: () => ({
    activeModel: null,
    isModelAvailable: true,
    isModelSelected: true,
  }),
}));

jest.mock('@/services/websocketService', () => ({
  websocketService: {
    connect: jest.fn().mockResolvedValue(undefined),
    sendMessage: jest.fn(),
    addMessageHandler: jest.fn(),
    removeMessageHandler: jest.fn(),
  },
}));

jest.mock('@/services/fileService', () => ({
  fileService: {
    uploadFile: jest.fn(),
    getFileMetadata: jest.fn(),
  },
}));

jest.mock('@/utils/pdfExport', () => ({
  exportChatToPDF: jest.fn(),
  canExportPDF: jest.fn(() => false),
}));

jest.mock('@/services/apiService', () => ({
  apiService: { get: jest.fn(), post: jest.fn() },
  tokenService: { getToken: jest.fn(() => 'test-token') },
}));

jest.mock('@/hooks/useToast', () => ({
  useToast: () => ({
    showSuccess: jest.fn(),
    showError: jest.fn(),
  }),
}));

// Minimal stub for child components that are not under test
jest.mock('../ChatMessage', () => {
  const MockChatMessage = (props: { content: string }) => (
    <div data-testid="chat-message">{props.content}</div>
  );
  MockChatMessage.displayName = 'ChatMessage';
  return { __esModule: true, default: MockChatMessage };
});

jest.mock('../ChatInput', () => {
  const MockChatInput = () => <div data-testid="chat-input" />;
  MockChatInput.displayName = 'ChatInput';
  return { __esModule: true, default: MockChatInput };
});

jest.mock('../../DotsSpinner/DotsSpinner', () => ({
  DotsSpinner: () => <div data-testid="dots-spinner" />,
}));

jest.mock('../../ui/button', () => ({
  Button: (props: React.ButtonHTMLAttributes<HTMLButtonElement> & { asChild?: boolean; variant?: string; size?: string; children: React.ReactNode }) => {
    const { asChild, variant, size, ...rest } = props;
    return <button {...rest} />;
  },
}));

/* ------------------------------------------------------------------ */
/*  Helpers                                                           */
/* ------------------------------------------------------------------ */

const ORGANIZATION_KEY = 'organization';

function renderChatArea(id: string) {
  return render(
    <MemoryRouter>
      <ChatArea content={[]} id={id} files={[]} />
    </MemoryRouter>,
  );
}

/* ------------------------------------------------------------------ */
/*  Tests                                                             */
/* ------------------------------------------------------------------ */

describe('ChatArea – new-chat initial organization message (regression)', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    localStorage.clear();
  });

  it('should inject the initial organization message when id="new" and organization is set', async () => {
    localStorage.setItem(ORGANIZATION_KEY, 'Acme Corp');

    await act(async () => {
      renderChatArea('new');
    });

    // The fix ensures setMessages is called with an array containing the
    // organization prompt whenever id === 'new' and an org exists.
    expect(mockSetMessages).toHaveBeenCalled();

    const calls = mockSetMessages.mock.calls;
    const orgMessageCall = calls.find((call: unknown[][]) => {
      const msgs = call[0];
      return (
        Array.isArray(msgs) &&
        msgs.length === 1 &&
        msgs[0].content.includes('Acme Corp')
      );
    });

    expect(orgMessageCall).toBeDefined();
    const injectedMsg = orgMessageCall![0][0];
    expect(injectedMsg.isUser).toBe(true);
    expect(injectedMsg.content).toContain(
      'Tell me something about your organization: Acme Corp',
    );
  });

  it('should NOT inject the initial organization message when no organization is stored', async () => {
    // organization key is NOT set in localStorage
    await act(async () => {
      renderChatArea('new');
    });

    const calls = mockSetMessages.mock.calls;
    const orgMessageCall = calls.find((call: unknown[][]) => {
      const msgs = call[0];
      return (
        Array.isArray(msgs) &&
        msgs.length === 1 &&
        msgs[0].content?.includes('organization')
      );
    });

    expect(orgMessageCall).toBeUndefined();
  });

  it('should NOT inject the initial organization message for an existing chat id', async () => {
    localStorage.setItem(ORGANIZATION_KEY, 'Acme Corp');

    await act(async () => {
      renderChatArea('existing-session-123');
    });

    // For an existing chat with empty content, setMessages should not be called
    // with the initial org message via the new-chat useEffect.
    const calls = mockSetMessages.mock.calls;
    const orgNewChatCall = calls.find((call: unknown[][]) => {
      const msgs = call[0];
      return (
        Array.isArray(msgs) &&
        msgs.length === 1 &&
        msgs[0].id?.startsWith('initial-')
      );
    });

    expect(orgNewChatCall).toBeUndefined();
  });

  it('should re-inject the organization message when navigating back to id="new"', async () => {
    localStorage.setItem(ORGANIZATION_KEY, 'Acme Corp');

    // First render with id="new"
    const { unmount } = await act(async () => {
      return renderChatArea('new');
    });

    const firstRenderCalls = mockSetMessages.mock.calls.length;
    expect(firstRenderCalls).toBeGreaterThan(0);

    // Simulate navigating away: unmount and clear mocks
    unmount();
    mockSetMessages.mockClear();

    // Navigate back to "new" — this is the scenario the bug fix addresses.
    // Before the fix, the convertMessagesWithFiles effect might not re-fire
    // because its deps (content=[], files=[]) haven't changed.
    await act(async () => {
      renderChatArea('new');
    });

    const secondRenderCalls = mockSetMessages.mock.calls;
    const orgMessageCall = secondRenderCalls.find((call: unknown[][]) => {
      const msgs = call[0];
      return (
        Array.isArray(msgs) &&
        msgs.length === 1 &&
        msgs[0].content?.includes('Acme Corp')
      );
    });

    expect(orgMessageCall).toBeDefined();
  });
});
