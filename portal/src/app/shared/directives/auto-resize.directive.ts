import { Directive, ElementRef, HostListener, AfterViewInit, inject } from '@angular/core';

@Directive({
  selector: 'textarea[autoResize]',
  standalone: true,
})
export class AutoResizeDirective implements AfterViewInit {
  private el = inject(ElementRef<HTMLTextAreaElement>);

  @HostListener('input')
  onInput(): void { this.resize(); }

  ngAfterViewInit(): void { this.resize(); }

  private resize(): void {
    const el = this.el.nativeElement;
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 200) + 'px';
  }
}
