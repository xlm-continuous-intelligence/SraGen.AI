import { FC, ReactNode } from 'react';
import Logo from '@/components/shared/Logo';
import UserMenu from '@/components/layout/UserMenu';
import Typer from '../typer/Typer';

interface HeaderProps {
  currentPage: string;
  actionItems?: ReactNode;
}

const Header: FC<HeaderProps> = ({ currentPage, actionItems }) => {
  return (
    <header className="h-16 w-full">
      <div className="h-full px-6 flex items-center">
          <img 
            src='/images/auth-logo.jpg' 
            alt='Logo' 
            className="h-12 w-auto"
          />
        <div className="flex flex-col items-center absolute top-[50px] z-10">
          <div className="text-sm mt-1">
            <span className="text-[#003296] font-medium">Continuous</span>
            <span className="ml-1">
              <Typer />
            </span>
          </div>
        </div>
        <div className="w-full flex items-center justify-between ml-[74px]">
          <div className="flex items-center gap-4">
            <h1 className="text-lg">{currentPage}</h1>
            {actionItems}
          </div>
          <UserMenu />
        </div>
      </div>
    </header>
  );
};

export default Header;
